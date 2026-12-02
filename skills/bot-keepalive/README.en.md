# bot-keepalive

Check Orca's connection from your Mac to Claude on a Grok cloud computer and help keep it available.

[简体中文](README.md) · [MIT](LICENSE)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.png">
  <img src="docs/readme/hero-light.png" alt="A short run of heartbeats.jsonl, ending with a final line" width="838">
</picture>

Keepalive step only: `scripts/heartbeat_loop.py`, interval 2 seconds, ending with `final`. Normally it writes once a minute until the deadline you set.

## Quick start

```sh
gh repo clone bmdy6/skill-bot-keepalive .agents/skills/bot-keepalive
```

Then tell your agent:

> Use bot-keepalive to check the remote session connection, then keep it alive for 1 hour.

Requires Python 3, a skill-capable agent, `gh` and network access.

## What you get

- **Connection checks.** The agent checks the target Orca pane on your Mac and uses host, network, SSH, and service evidence to locate the problem.
- **Keepalive.** `scripts/heartbeat_loop.py` aims to write a local heartbeat to `heartbeats.jsonl` every minute. The agent checks about every 10 minutes.
- **Disconnect repair.** After consecutive ping failures, `scripts/netwatch.sh` runs gentle rebind and restun commands. Before restarting Tailscale, the agent checks authorization and verifies the current fault again.

## How it works

1. The agent identifies the target Orca pane, checks the connection, and records the evidence source.
2. The agent starts the heartbeat script in the background. A normal first launch writes immediately and then targets a 60-second interval.
3. The agent waits in chunks, checks about every 10 minutes, and hands off about every 30 minutes. After a disconnect report it checks the same pane. Interactive verification requires fresh output in response to input.
4. When the script can run at the deadline, it writes `final` and exits. The agent uses `summary.json` to report known outages, unverified periods, and the actual stop outcome.

## Measured (one 1-hour trial)

| | Per-minute agent heartbeats | Lean mode (this skill) |
|---|---|---|
| Agent tool calls per hour | ~130 | 15 |
| Max gap between heartbeats | 87–234 s across runs | 60 s |
| Heartbeats | 62–66 / hour, all written | 60 / 60, all written |

These results come from earlier heartbeat tests. Usage with the added target-pane checks still needs a live test. Other activity can affect shared usage counters.

## Lesson from testing

When the platform suspends the cloud computer, its heartbeat and watchdog scripts pause with it. Whether continuous waiting prevents sleep still needs verification. Record heartbeat gaps by duration and confirm sleep only with matching power or platform events. [Cursor staff response](https://forum.cursor.com/t/repeated-grok-bot-computer-freezes/177271/7)

## Options

| Option | Purpose |
|---|---|
| Duration | Authorized duration; the example requests 1 hour. Only you can extend the deadline. |
| Lean mode | The default. A background script writes heartbeats; the agent checks about every 10 minutes. |
| Per-minute agent heartbeats | Use this only when you ask the agent itself to wake every minute. It costs several times more quota. |


## Auto-heal disconnects

Public endpoint changes can stale the cloud-to-peer DERP path while the reverse path still works. By default, `scripts/netwatch.sh` pings every 30 seconds; after 2 consecutive failures it runs gentle `debug rebind` and `debug restun`, at most once per minute, and logs repairs without quota usage. It never runs `down`/`up`, restarts tailscaled, or touches the client or remote daemon.

A successful ping verifies peer reachability. After recovery, also verify interaction in the same Orca pane on the Mac.

Start with nohup; a supervisor can restart a missing process. Duplicate starts exit 0 via flock:

```sh
nohup env TS_CLI=/path/to/tailscale TS_SOCKET=/path/to/ts.sock PEER_IP=100.x.x.x \
  LOG=netwatch.log bash scripts/netwatch.sh >/dev/null 2>&1 &
```

## FAQ and boundaries

**Does it guarantee no disconnects or sleep?** No. Neither uninterrupted connections nor an always-awake computer are guaranteed.

**What do successful heartbeats show?** The script wrote its records. Verify pane availability with client evidence.

**Does it start again after the deadline?** No. It stops and never auto-repeats.

**Can I attribute the usage change to this run alone?** No. Usage windows are usually shared account-wide.

**When can the agent restart Tailscale?** It can restart the affected side once when authorized, after gentle recovery has failed and a fresh check confirms the fault persists. Netwatch's automatic actions are limited to rebind and restun.

<details><summary>Rights and legal detail</summary>

Released under the MIT License. The skill guides connection checks, keepalive and gentle disconnect repair within the authorized time. It guarantees neither uninterrupted connections nor an always-awake computer, never auto-repeats, and does not attribute shared account usage to one run alone.

</details>

## Contributing

Open a reproducible issue or pull request.

## License

[MIT](LICENSE).
