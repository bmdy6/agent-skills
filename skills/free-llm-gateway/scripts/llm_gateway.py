#!/usr/bin/env python3
"""Zero-dependency OpenAI-compatible client with free-first gateway + official fallback.

Tier 1 (primary):  Local FreeLLMAPI aggregator (http://127.0.0.1:3001/v1, model=auto)
Tier 2 (fallback): Official DeepSeek API       (https://api.deepseek.com/v1, model=deepseek-chat)

Keys are resolved from environment variables first, then ~/.config/ai-vault/vault.json.
Secrets are never printed to stdout, stderr, or exception messages.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from http.client import HTTPConnection, HTTPSConnection
import json
import os
from pathlib import Path
import ssl
import sys
import time
from urllib.parse import urlsplit

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
DEFAULT_VAULT_PATH = Path("~/.config/ai-vault/vault.json")


@dataclass(frozen=True)
class TierConfig:
    name: str
    base_url: str
    model: str
    env_key: str
    vault_group: str
    vault_service: str
    vault_key: str


class GatewayError(RuntimeError):
    """Sanitized gateway error without credentials or response bodies."""


def validate_base_url(url: str) -> str:
    parsed = urlsplit(url)
    allowed = parsed.scheme == "https" or (
        parsed.scheme == "http" and parsed.hostname in LOOPBACK_HOSTS
    )
    if (
        not allowed
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "base_url must use HTTPS or loopback HTTP without credentials/query/fragment"
        )
    return url.rstrip("/")


def default_tiers() -> list[TierConfig]:
    return [
        TierConfig(
            name="free_gateway",
            base_url=validate_base_url(
                os.environ.get("FREELMAPI_BASE_URL", "http://127.0.0.1:3001/v1")
            ),
            model=os.environ.get("FREELMAPI_MODEL", "auto"),
            env_key="FREELMAPI_API_KEY",
            vault_group="model-providers",
            vault_service="freellmapi",
            vault_key="FREELMAPI_API_KEY",
        ),
        TierConfig(
            name="deepseek_official",
            base_url=validate_base_url(
                os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
            ),
            model=os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
            env_key="DEEPSEEK_API_KEY",
            vault_group="model-providers",
            vault_service="deepseek",
            vault_key="DEEPSEEK_API_KEY",
        ),
    ]


def resolve_tier_key(tier: TierConfig, *, vault_path: Path = DEFAULT_VAULT_PATH) -> tuple[str | None, str]:
    """Return (secret_or_none, source_label). Never expose secret in source_label."""
    env_val = os.environ.get(tier.env_key)
    if isinstance(env_val, str) and env_val.strip():
        return env_val.strip(), f"env:{tier.env_key}"

    expanded = vault_path.expanduser()
    if not expanded.is_file():
        return None, "missing_vault_file"
    try:
        vault = json.loads(expanded.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None, "unreadable_vault"
    try:
        entry = vault[tier.vault_group][tier.vault_service][tier.vault_key]
    except (KeyError, TypeError):
        return None, f"missing_vault:{tier.vault_group}/{tier.vault_service}/{tier.vault_key}"
    if isinstance(entry, dict):
        entry = entry.get("value")
    if isinstance(entry, str) and entry.strip():
        return entry.strip(), f"vault:{tier.vault_group}/{tier.vault_service}/{tier.vault_key}"
    return None, f"empty_vault:{tier.vault_group}/{tier.vault_service}/{tier.vault_key}"


def _ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    if ctx.cert_store_stats().get("x509_ca", 0) > 0:
        return ctx
    try:
        import certifi  # type: ignore[import-not-found]
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        pass
    for cafile in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt"):
        if os.path.isfile(cafile):
            return ssl.create_default_context(cafile=cafile)
    return ctx


def _open_connection(base_url: str, *, connect_timeout: float) -> tuple[HTTPConnection, str]:
    parsed = urlsplit(validate_base_url(base_url))
    port = parsed.port or (80 if parsed.scheme == "http" else 443)
    if parsed.scheme == "http":
        conn: HTTPConnection = HTTPConnection(parsed.hostname, port, timeout=connect_timeout)
    else:
        conn = HTTPSConnection(
            parsed.hostname, port, timeout=connect_timeout, context=_ssl_context()
        )
    return conn, parsed.path.rstrip("/")


def _post_json(
    base_url: str,
    endpoint: str,
    payload: dict,
    api_key: str,
    *,
    connect_timeout: float = 5.0,
    timeout: float = 60.0,
) -> dict:
    conn, prefix = _open_connection(base_url, connect_timeout=connect_timeout)
    try:
        conn.connect()
        if conn.sock is not None:
            conn.sock.settimeout(timeout)
        conn.request(
            "POST",
            prefix + endpoint,
            body=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + api_key,
                "Content-Type": "application/json",
            },
        )
        resp = conn.getresponse()
        if resp.status != 200:
            raise GatewayError(f"HTTP_{resp.status}")
        raw = resp.read(2 * 1024 * 1024 + 1)
        if len(raw) > 2 * 1024 * 1024:
            raise GatewayError("response_too_large")
        return json.loads(raw)
    finally:
        conn.close()


def _probe_models(base_url: str, api_key: str | None, *, timeout: float = 5.0) -> dict:
    conn, prefix = _open_connection(base_url, connect_timeout=timeout)
    headers = {"Authorization": "Bearer " + api_key} if api_key else {}
    started = time.monotonic()
    try:
        conn.connect()
        if conn.sock is not None:
            conn.sock.settimeout(timeout)
        conn.request("GET", prefix + "/models", headers=headers)
        resp = conn.getresponse()
        raw = resp.read(512 * 1024)
        elapsed_ms = round((time.monotonic() - started) * 1000)
        count = None
        if resp.status == 200:
            try:
                data = json.loads(raw)
                if isinstance(data, dict) and isinstance(data.get("data"), list):
                    count = len(data["data"])
            except json.JSONDecodeError:
                pass
        return {
            "reachable": True,
            "http_status": resp.status,
            "model_count": count,
            "elapsed_ms": elapsed_ms,
        }
    except OSError as exc:
        return {
            "reachable": False,
            "error": type(exc).__name__,
            "elapsed_ms": round((time.monotonic() - started) * 1000),
        }
    finally:
        conn.close()


def chat_completion(
    messages: list[dict],
    *,
    max_tokens: int = 512,
    temperature: float | None = None,
    response_format: dict | None = None,
    timeout: float = 60.0,
    tiers: list[TierConfig] | None = None,
    vault_path: Path = DEFAULT_VAULT_PATH,
) -> dict:
    """Send a chat completion trying free_gateway first, then official fallback."""
    chain = tiers or default_tiers()
    errors: list[dict] = []

    for idx, tier in enumerate(chain):
        key, source = resolve_tier_key(tier, vault_path=vault_path)
        if not key:
            errors.append({"tier": tier.name, "error": source})
            continue
        payload: dict = {
            "model": tier.model,
            "messages": messages,
            "max_tokens": max_tokens,
        }
        if temperature is not None:
            payload["temperature"] = temperature
        if response_format is not None:
            payload["response_format"] = response_format
        started = time.monotonic()
        try:
            raw = _post_json(
                tier.base_url,
                "/chat/completions",
                payload,
                key,
                timeout=timeout,
            )
            choices = raw.get("choices") or []
            if not choices or not isinstance(choices[0], dict):
                raise GatewayError("missing_choices")
            content = (choices[0].get("message") or {}).get("content", "")
            return {
                "ok": True,
                "tier": tier.name,
                "base_url": tier.base_url,
                "requested_model": tier.model,
                "served_model": raw.get("model") or tier.model,
                "content": content,
                "elapsed_ms": round((time.monotonic() - started) * 1000),
                "fallback_used": idx > 0,
                "errors": errors,
                "raw": raw,
            }
        except (GatewayError, OSError, ValueError, KeyError, TypeError) as exc:
            kind = str(exc) if isinstance(exc, GatewayError) else type(exc).__name__
            errors.append({"tier": tier.name, "error": kind})

    raise GatewayError(f"all_tiers_failed: {json.dumps(errors, ensure_ascii=False)}")


def cmd_check() -> int:
    tiers = default_tiers()
    report = []
    ready_count = 0
    for tier in tiers:
        key, source = resolve_tier_key(tier)
        probe = _probe_models(tier.base_url, key)
        ready = bool(key and probe.get("reachable") and probe.get("http_status") == 200)
        if ready:
            ready_count += 1
        report.append(
            {
                "tier": tier.name,
                "base_url": tier.base_url,
                "model": tier.model,
                "credential_present": bool(key),
                "credential_source": source,
                "probe": probe,
                "ready": ready,
            }
        )
    print(json.dumps({"ok": ready_count > 0, "tiers": report}, ensure_ascii=False, indent=2))
    return 0 if ready_count > 0 else 1


def cmd_probe() -> int:
    try:
        res = chat_completion(
            [{"role": "user", "content": "只回复OK"}],
            max_tokens=16,
            timeout=30.0,
        )
    except GatewayError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1
    out = {k: v for k, v in res.items() if k != "raw"}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Free-first LLM gateway checker & probe")
    parser.add_argument("action", choices=("check", "probe"))
    args = parser.parse_args(argv)
    return cmd_check() if args.action == "check" else cmd_probe()


if __name__ == "__main__":
    raise SystemExit(main())
