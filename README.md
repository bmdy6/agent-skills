# agent-skills

**一套极简、跨端复用的个人 AI 武器库：统一管理全局提示词、自研技能、第三方开源工具清单与 MCP 接入目录，让 Claude Code、Codex、Antigravity / Gemini、GLM、DeepSeek 等任意客户端都能低摩擦复用。**

---

## 设计思路（为什么长这样）

早期版本（已归档的旧单仓）把所有提示词、技能副本、上千行客户端同步脚本和重型 worktree/PR/CI 流程捆在一起，结果随手装一个新开源工具（如 `agent-desktop`）不会走这套重流程，几周后各端资产就重新分裂、仓库也自然停更。

这次重构只守 **5 条极简原则**：

1. **一仓一池，不做重同步框架**：本仓是唯一的轻量真源；本机 `~/.agents/skills/` 是所有客户端共用的运行时技能池。
2. **用“AI 自举”取代多端适配脚本**：不给 Claude、Codex、Gemini、GLM 分别写几百行配置解析器。以后每接入一个新客户端或新模型，只发一句话让它读 [`BOOTSTRAP.md`](BOOTSTRAP.md) 自行完成配置和只读自检。
3. **自研收源码，第三方与 MCP 只收清单**：
   - 自研技能体量小、纯 Markdown 为主，全部收在 `skills/`；
   - 第三方技能与 CLI 写在 [`THIRD_PARTY.md`](THIRD_PARTY.md)（记用途和拉取最新命令），绝不拷源码进本仓；
   - 自研 MCP 源码留在各自独立仓库，本仓 [`MCP.md`](MCP.md) 只收接入目录、分组和验证命令，避免依赖冲突和单仓膨胀。
4. **公私严格分离**：本仓公开，绝不写入公司内网地址、本机用户名路径、密钥或 Token。公司 MCP 与本机绝对路径全部放进本机私有文件 `~/.agents/private.md`（可随 `ai-vault` 私有备份）。
5. **提示词按“授权 + 红线”瘦身，危险能力隔离**：
   - 全局只常驻约 30 行的 [`prompts/core.md`](prompts/core.md)（闭环授权、硬红线、表达判断、工具路由），领域 SOP 下沉回 Skill 按需加载；
   - 高主动性的「项目负责人/长期维护者」指令拆到 [`prompts/owner-mode.md`](prompts/owner-mode.md)，只在新项目根目录按需启用，防止稳定项目被顺手重构改坏行为。

```text
bmdy6/agent-skills/        # 公开真源（轻量，无重流程）
├── README.md              # 总览与设计思路（本文）
├── BOOTSTRAP.md           # 给任意新 AI 的“一句话自举说明书”
├── prompts/
│   ├── core.md            # 极简全局提示词（全端共用）
│   └── owner-mode.md      # 项目负责人增强块（仅新项目按需启用）
├── THIRD_PARTY.md         # 第三方开源技能 & CLI 拉取清单
├── MCP.md                 # 自研 + 公开第三方 MCP 接入目录（按组分类）
├── skills/                # 20 个自研技能源码
└── scripts/
    ├── link.sh            # ~65 行幂等软链脚本（打齐本机多端目录）
    └── ...                # 原有跨模型审查脚本（agy-ask / grok-ask / cross-review）

~/.agents/                 # 本机运行时层（不上公开仓）
├── skills/                # 全端统一技能池（自研软链 + 第三方安装）
└── private.md             # 仅存公司 MCP、本机路径与 ai-vault 键名
```

---

## 日常怎么用（3 条极简维护规则）

1. **接入全新 AI 客户端（如 GLM / DeepSeek / 新 IDE）**：直接把 [`BOOTSTRAP.md`](BOOTSTRAP.md) 顶部的那句话发给它，让它自举接入 `core.md`、`~/.agents/skills/` 和 `core` 组 MCP。
2. **新装一个开源工具或第三方技能**：装进 `~/.agents/skills/`，往 [`THIRD_PARTY.md`](THIRD_PARTY.md) 追加一行；如果某个客户端不原生读 `~/.agents/skills/`，跑一遍 `bash scripts/link.sh` 刷新软链。
3. **写完一个新自研技能或新 MCP**：技能放进 `skills/<name>/SKILL.md` 并跑 `bash scripts/link.sh`；MCP 留在它自己的独立仓库，只在 [`MCP.md`](MCP.md) 补一行记录。

---

## 安装与本机软链

只安装自研技能（给其他机器或他人复用）：

```bash
npx skills add bmdy6/agent-skills
npx skills add bmdy6/agent-skills --skill pr-delivery-review
```

本机克隆本仓后，一键将自研技能与公共池 `~/.agents/skills/` 同步到各客户端目录：

```bash
bash scripts/link.sh --dry-run            # 先预览要建立的软链
bash scripts/link.sh                      # 同步技能软链（不覆盖已有文件）
bash scripts/link.sh --prompts --dry-run  # 预览将全局提示词切换为 prompts/core.md
```

---

## 自研技能清单（20 个）

| 技能 | 用在什么时候 |
| --- | --- |
| [`ai-vault`](skills/ai-vault/SKILL.md) | 通过已安装的 `ai-vault` CLI 安全检索、检测与管理本机 API Key 与凭据 |
| [`bot-keepalive`](skills/bot-keepalive/SKILL.md) | 检查并尽量维持 Mac 上 Orca 与云端会话的连接 |
| [`challenging-decisions`](skills/challenging-decisions/SKILL.md) | 用于重大架构、共享契约、跨模块、外部集成或难逆转决策 |
| [`design-from-sites`](skills/design-from-sites/SKILL.md) | 从参考网站提取可追溯到 CSS 选择器与行号的设计规范 |
| [`flutter-ui-reader`](skills/flutter-ui-reader/SKILL.md) | 用于 Android Flutter App 界面自动化，按界面文字精确定位、点击 |
| [`free-llm-gateway`](skills/free-llm-gateway/SKILL.md) | 为项目/脚本/Agent 接入「本地免费聚合网关优先 + DeepSeek 官方最终兜底」LLM 路由 |
| [`learning-knowledge-workflow`](skills/learning-knowledge-workflow/SKILL.md) | 用于学习、复习、暂存知识素材、批次整理与个人知识沉淀 |
| [`life-decision-guide`](skills/life-decision-guide/SKILL.md) | 按《高性价比人生指南》查证条目并排序回答具体人生决策 |
| [`pr-delivery-review`](skills/pr-delivery-review/SKILL.md) | 用于 commit、push、开 PR、标记 ready 或合并前的独立复核 |
| [`project-director`](skills/project-director/SKILL.md) | 当任务涉及已核实的个人项目并需要多模块完整交付时使用 |
| [`project-materials`](skills/project-materials/SKILL.md) | 为指定项目生成结构化调研素材包（快照、方向、证据、manifest） |
| [`readme-from-code`](skills/readme-from-code/SKILL.md) | 读代码写 README：实际运行命令核对用法，每句说明回代码验证 |
| [`replay-pi-session-request`](skills/replay-pi-session-request/SKILL.md) | 把真实 session JSONL 重建成 API 请求并二分定位上游报错触发变量 |
| [`resolving-merge-conflicts`](skills/resolving-merge-conflicts/SKILL.md) | 用于当前 git merge 或 rebase 存在冲突时 |
| [`siltop-health`](skills/siltop-health/SKILL.md) | 用 siltop 只读检查 Apple Silicon Mac 内存、CPU 与热状态 |
| [`style-polish`](skills/style-polish/SKILL.md) | 从本地 agent 会话提取中文文风档案，再按你的口吻润色文字 |
| [`task-handoff`](skills/task-handoff/SKILL.md) | 仅在明确要求交接、接力、续接上下文时手动触发 |
| [`unify-ci-model-review`](skills/unify-ci-model-review/SKILL.md) | 将多仓库漂移的模型审查 CI 收敛为单一可复用工作流 |
| [`using-codegraph`](skills/using-codegraph/SKILL.md) | 用于跨文件调用链、跨模块影响分析或受影响测试 |
| [`writing-issues`](skills/writing-issues/SKILL.md) | 把具体问题整理为带证据与验收标准的 GitHub Issue |

## 审查脚本

[`scripts/`](scripts/README.md) 同时提供 `grok-ask`、`agy-ask` 和 `cross-review` 跨模型交叉审查命令，安装方式与边界见脚本说明。

## 许可

[MIT](LICENSE)
