"""One small conditional request per official source. Never run returned content."""

import datetime
import hashlib
import json
import os
import re
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path.home() / ".local/share/xiaoying-capabilities"
SOURCES = {
    "pro": "https://help.openai.com/en/articles/9793128-about-chatgpt-pro-tiers",
    "ultra": "https://one.google.com/about/google-ai-plans/",
    "openai-news": "https://help.openai.com/en/articles/6825453-chatgpt-release-notes",
    "gemini-news": "https://blog.google/products-and-platforms/products/gemini/rss/",
}


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.lines = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "svg", "template"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "svg", "template"):
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden and data.strip():
            self.lines.append(" ".join(data.split())[:360])


def check(root, name, url):
    cache = root / (name + ".json")
    old = json.loads(cache.read_text()) if cache.exists() else {}
    with tempfile.TemporaryDirectory() as d:
        hdr = Path(d) / "headers"
        body = Path(d) / "body"
        args = [
            "/usr/bin/curl",
            "-q",
            "-s",
            "--max-time",
            "14",
            "--compressed",
            "--max-filesize",
            "524288",
            "-D",
            str(hdr),
            "-o",
            str(body),
            "-w",
            "%{http_code} %{size_download}",
        ]
        for field, key in [
            ("If-None-Match", "etag"),
            ("If-Modified-Since", "last-modified"),
        ]:
            if old.get(key):
                args.extend(["-H", field + ": " + old[key]])
        r = subprocess.run([*args, url], capture_output=True, text=True, check=False)
        status, _, count = r.stdout.partition(" ")
        size = int(float(count or 0))
        if status == "304" and old and not r.returncode:
            return "未变", size
        if r.returncode or status != "200":
            return "未核实 HTTP " + status + " curl " + str(r.returncode), size
        h = Text()
        h.feed(body.read_text(errors="replace"))
        lines = list(dict.fromkeys(h.lines))
        text = "\n".join(lines)
        if len(text) < 600 or not re.search(
            "ChatGPT|Google AI|Gemini", text, re.IGNORECASE
        ):
            return "内容不足，需官方文本复核", size
        # ETags are case sensitive.
        fields = {
            k.lower(): v
            for k, v in re.findall(
                r"(?im)^(etag|last-modified):[ \t]*([^\r\n]+)", hdr.read_text()
            )
        }
        digest = hashlib.sha256(text.encode()).hexdigest()
        if old.get("digest") == digest:
            return "未变", size
        new = [x for x in lines if x not in old.get("lines", [])]
        removed = [x for x in old.get("lines", []) if x not in lines]
        (root / (name + ".diff")).write_text(
            "\n".join(["+ " + x for x in new] + ["- " + x for x in removed])
        )
        tmp = cache.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(dict(fields, digest=digest, lines=lines), ensure_ascii=False)
        )
        tmp.replace(cache)
        return ("变动待核" if old else "首次基线"), size


def main():
    os.umask(0o077)
    root = ROOT / "cache"
    root.mkdir(exist_ok=True)
    total = 0
    report = []
    for name, url in SOURCES.items():
        status, size = check(root, name, url)
        total += size
        report.append(f"{name} {status}")
    stamp = datetime.datetime.now().astimezone().isoformat(timespec="minutes")
    entry = stamp + " 官方文本 " + str(total) + " B；" + "，".join(report)
    log = ROOT / "检查记录.md"
    history = log.read_text().splitlines() if log.exists() else []
    log.write_text("\n".join(history[-13:] + [entry]) + "\n")
    print(log.read_text().splitlines()[-1])


if __name__ == "__main__":
    main()
