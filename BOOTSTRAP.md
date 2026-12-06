# 给任意新 AI 的自举接入指南（BOOTSTRAP）

当你换到一个新客户端或新模型（Claude Code、Codex、Antigravity / Gemini、GLM、DeepSeek、Cursor、OpenCode 等）时，**不要专门为它写同步脚本**，直接把下面这句话发给它即可：

> 请先阅读本仓库的 `BOOTSTRAP.md`，以及本机私有配置 `~/.agents/private.md`（若存在）。按里面的清单把全局提示词、公共技能池 `~/.agents/skills/` 和 `core` 组 MCP 接入你当前的客户端配置，完成最小只读验证后告诉我哪些已接通、哪些需要我手动授权。

---

## 接手 AI 的执行步骤

### 1. 先盘点现状（只读）

1. 检查你当前客户端已经加载的：
   - 全局提示词文件位置（常见如 `~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md`、`~/.gemini/GEMINI.md` 或客户端自身的全局规则文件）；
   - 已发现的 Skills 目录（优先确认是否已读取 `~/.agents/skills/`）；
   - 当前已接通的 MCP 工具列表。
2. 如果 `~/.agents/private.md` 存在，一并读取它（里面记录了本机路径覆盖、公司内网 MCP 和 `ai-vault` 键名；**不要把里面的内容写进任何公开仓库**）。

### 2. 接入全局提示词

- 将当前客户端的全局提示词指向本仓库的 `prompts/core.md`（优先软链；若客户端不支持软链则复制并注明来源）。
- **不要**把 `prompts/owner-mode.md` 写入全局提示词；它只用于个别新项目的项目级配置。

### 3. 接入公共技能池

本机所有技能（自研技能软链 + 第三方技能安装）统一汇聚在 **`~/.agents/skills/`**：

1. 如果你的客户端原生读取 `~/.agents/skills/`，无需额外复制；
2. 如果你的客户端只读自有目录（例如 `~/.claude/skills/`、`~/.codex/skills/`），将 `~/.agents/skills/` 下的技能软链到该目录，或直接运行本仓库的 `bash scripts/link.sh --dry-run` 预览后执行 `bash scripts/link.sh`；
3. 如果这是一台全新的电脑、`~/.agents/skills/` 为空，再按 `THIRD_PARTY.md` 中的命令拉取需要的第三方技能与 CLI。

### 4. 按分组接入 MCP（不要一次性全塞）

阅读 `MCP.md`（以及本机 `~/.agents/private.md`）：

- **默认只接入 `core` 组**，避免把所有低频工具塞进上下文导致选工具准确率下降；
- `work` 组仅在涉及公司任务时接入；`optional` 组按任务需要临时接入；
- **增量更新配置文件**：保留客户端原有的其他配置项，不清空用户已有配置；
- **凭据边界**：绝不读取 `.env`，绝不跨客户端复制 OAuth Token。需要 API Key 的服务从环境变量或 `ai-vault` 按键名注入；OAuth 服务（如 Linear）在当前客户端独立完成授权。

### 5. 最小验证与回报

只有**完成 MCP 初始化并成功执行 1 次只读工具调用**才算接通；配置文件存在或命令已安装不算接通。最后用简短表格回报：

- 已接通的提示词与技能池路径；
- 已验通的 MCP 列表（附验证调用名）；
- 仍需用户手动动作的项目（例如浏览器 OAuth 登录、缺少某个环境变量或内网不可达）。
