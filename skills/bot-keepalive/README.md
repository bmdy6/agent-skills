# bot-keepalive

检查并尽量维持 Mac 上 Orca 与 Grok 云端 Claude 会话的连接。

[English](README.en.md) · [MIT](LICENSE)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.zh-CN.png">
  <img src="docs/readme/hero-light.zh-CN.png" alt="一次短时运行写出的 heartbeats.jsonl，最后一条是 final" width="838">
</picture>

保活环节演示：`scripts/heartbeat_loop.py` 写入 `heartbeats.jsonl`，这里间隔为 2 秒，到截止时间写出 `final`。正常使用时每分钟写一次，直到你设定的截止时间。

## 快速开始

```sh
gh repo clone bmdy6/skill-bot-keepalive .agents/skills/bot-keepalive
```

然后告诉你的 agent：

> 用 bot-keepalive 先检查远程会话连接，再保活一小时。

需要 Python 3 和能使用技能的 agent；克隆需要 `gh` 和网络。

## 你会得到什么

- **连接检查。** agent 核对 Mac 上的目标 Orca 窗格，并用主机、网络、SSH 和服务证据定位问题。
- **保活。** `scripts/heartbeat_loop.py` 以每分钟一次为目标往 `heartbeats.jsonl` 写入本地心跳。agent 大约每 10 分钟检查一次。
- **断线修复。** `scripts/netwatch.sh` 在连续 ping 不通时做温和的 rebind 和 restun。尝试重启 Tailscale 前，agent 会确认授权并即时复查当前故障。

## 如何工作

1. agent 确认目标 Orca 窗格，检查连接并记录证据来源。
2. agent 启动后台心跳脚本。首次正常启动立即写入，之后以 60 秒为目标间隔。
3. agent 分段等待，大约每 10 分钟检查一次、每 30 分钟接力一次。报障后检查同一窗格。验收可交互性时，以本次输入得到新输出为准。
4. 脚本在截止时能够运行的话，写出 `final` 后退出。agent 在 `summary.json` 记录已知中断、未核实时段和实际停止情况。

## 实测（一次一小时）

| | 旧办法：agent 每分钟自己写 | 省额度模式（本技能） |
|---|---|---|
| 每小时工具调用 | 约 130 次 | 15 次 |
| 心跳最大间隔 | 87 到 234 秒（多次运行） | 60 秒 |
| 心跳 | 每小时 62 到 66 次，全部写成功 | 60 次，全部写成功 |

表中是此前的心跳实测。加入目标窗格检查后的用量还待实测。共享额度的变化受同账户其他任务影响。

## 实测得到的教训

平台暂停云电脑时，机内心跳和守护脚本会一起暂停。持续等待的防休眠效果仍待验证。心跳空档先按时长记录，有对应的电源或平台事件时才确认休眠。[Cursor 官方说明](https://forum.cursor.com/t/repeated-grok-bot-computer-freezes/177271/7)

## 选项

| 选项 | 用途 |
|---|---|
| 时长 | 以你授权的时间为准，示例请求是 1 小时。除非你明确延长，截止时间不会改。 |
| 省额度模式 | 默认做法。后台脚本写心跳，agent 大约每 10 分钟检查一次。 |
| 逐分钟由 agent 写心跳 | 只有在你明确要求 agent 自己每分钟醒来时才用。额度会多花好几倍。 |


## 自动修复断线

公网端点变化可能使云端电脑到对端的 DERP 中转路径失效，即使反方向仍通。`scripts/netwatch.sh` 默认每 30 秒 ping 对端，连续 2 次不通就做温和的 `debug rebind` 和 `debug restun`，每分钟最多修复一次，记录日志；后台脚本不消耗额度。它不执行 `down`/`up`，不重启 tailscaled，也不碰客户端和远程守护进程。

ping 只验证对端可达。恢复后还要核对 Mac 上同一个 Orca 窗格的交互。

用 nohup 启动即可。如果你已有守护脚本，让它在进程不在时再执行同一条命令；脚本用 flock 保证只跑一份，已有实例时会以状态 0 退出：

```sh
nohup env TS_CLI=/path/to/tailscale TS_SOCKET=/path/to/ts.sock PEER_IP=100.x.x.x \
  LOG=netwatch.log bash scripts/netwatch.sh >/dev/null 2>&1 &
```

## 常见问题和边界

**它能保证永不断开或电脑永不休眠吗？** 不能。这个技能不保证永不断开，也不保证电脑永不休眠。

**心跳全成功说明什么？** 说明脚本写入成功。目标窗格的可用性由客户端证据确认。

**到截止时间后会自动再跑吗？** 不会。到点就停，不会自动续跑。

**额度变化能都算在这一次上吗？** 不能。用量窗口通常是整个账户共用的。

**什么时候可以重启 Tailscale？** 用户已授权，温和恢复失败，且即时复查确认对应端的故障仍存在时，可以重启该端一次。netwatch 的自动操作限于 rebind 和 restun。

<details><summary>权利与法律说明</summary>

本仓库以 MIT 许可证发布。技能在授权时限内指导连接检查、保活和温和断线修复；不保证永不断开或电脑永不休眠，不自动续跑，也不把账户共用的用量变化单独归到一次运行。

</details>

## 参与贡献

请提交可复现的问题或 pull request。

## 许可证

[MIT](LICENSE)。
