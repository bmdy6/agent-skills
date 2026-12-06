# 第三方开源技能与 CLI 清单

**原则**：第三方技能绝不把源码拷进本仓。所有安装统一落盘到本机公共技能池 `~/.agents/skills/`（配套 CLI 安装到 `~/.local/bin/` 或系统 `PATH`），换机器或换新客户端时让 AI 按下表拉取最新版本即可。

---

## 1. 通用高频（建议新机器优先安装）

| 名称 | 用途 | 上游来源 | 安装 / 拉取最新命令 |
| --- | --- | --- | --- |
| `agent-desktop` | 通过原生无障碍树操控桌面 GUI、截图、点按与读 UI 状态 | [vercel-labs/agent-desktop](https://github.com/vercel-labs/agent-desktop) | `npm install -g agent-desktop` 后 `npx skills add vercel-labs/agent-desktop` |
| `answer-me-with-html` | 把架构图、对比表、排查结论一键渲染成单页可视化 HTML | [QingYunA/answer-me-with-html](https://github.com/QingYunA/answer-me-with-html) | `npx skills add QingYunA/answer-me-with-html`（需 Node.js 20+） |
| `ego-browser` | 复用个人登录态 Chromium 浏览器，协作完成网页操作与测试 | Ego Lite 客户端自带 | 安装 Ego Lite 后，将 `~/.local/share/ego/ego-skills` 软链到 `~/.agents/skills/ego-browser` |
| `lark-*`（飞书套件） | 飞书文档、电子表格、多维表格、日历、任务、审批、IM、会议与妙记 | `@larksuite/cli`（飞书官方） | `npm install -g @larksuite/cli`，再用 `lark-cli` 同步官方技能包至 `~/.agents/skills/` |

---

## 2. 按场景选装

| 名称 | 用途 | 上游来源 | 安装 / 拉取最新命令 |
| --- | --- | --- | --- |
| `orca-cli` / `orchestration` | Orca worktree、终端、嵌入式浏览器与多 Agent 编排 | Orca 客户端自带 | 安装 Orca 后自动提供，或直接保留在 `~/.agents/skills/` |
| `agent-autoloop` | 配置 Agent 自动化中台（规则、事件插件、飞书/QQ/钉钉通道与跨机部署） | [KKKKhazix/agent-autoloop](https://github.com/KKKKhazix/agent-autoloop) | 安装至 `~/.agent-autoloop/app` 后，将 `skills/agent-autoloop` 软链到 `~/.agents/skills/` |
| `douyin-open-cli` | 抖音开放平台扫码授权、投稿、评论与 AI 分身管理 | `douyin-open-cli` 官方 | 安装官方 `douyin-open-cli` 后由其自带命令同步技能 |
| `xiaohongshu-layout-factory` | 把 IP 素材搭建成小红书 3:4 图集排版流水线 | [irenerachel/xiaohongshu-layout-factory-skill](https://github.com/irenerachel/xiaohongshu-layout-factory-skill) | `git clone https://github.com/irenerachel/xiaohongshu-layout-factory-skill.git ~/.agents/skills/xiaohongshu-layout-factory` |
| `qingsheng` | 中文社交与约会破冰、接话、邀约草稿与复盘 | [tomwong001/qingsheng-skill](https://github.com/tomwong001/qingsheng-skill) | 从仓库拉取 `skill/` 目录至 `~/.agents/skills/qingsheng` |

---

## 3. 自研独立仓库附带的配套技能

部分自研工具的技能强绑定对应仓库的 MCP，随各项目独立演进，不需要重复复制到本仓 `skills/`；本机按需软链进 `~/.agents/skills/` 即可：

| 来源仓库 | 附带技能 |
| --- | --- |
| [bmdy6/job-agent-mcp](https://github.com/bmdy6/job-agent-mcp) | `company-brief`、`greetings`、`jd-digest`、`learning-plan`、`platform-sync`、`resume-expand`、`job-agent-ops` |
| [bmdy6/zhiyin](https://github.com/bmdy6/zhiyin) | `wechat-mac-export` |
| [bmdy6/knowledge-mcp](https://github.com/bmdy6/knowledge-mcp) | `knowledge-search`、`knowledge-maintenance`、`writing` 等 |

---

## 4. 新增第三方技能的标准动作（10 秒）

1. 用上游命令安装到 `~/.agents/skills/<name>`；
2. 若使用 Claude Code / Codex 等不完全自动读取公共池的客户端，跑一次 `bash scripts/link.sh`；
3. 在本文件对应表格补一行名称、用途与安装命令。
