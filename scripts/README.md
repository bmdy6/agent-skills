# 网页交叉审查

`cross-review <目录> "<任务文本>"` 依次运行 Gemini (`agy-ask`) 和 Grok
(`grok-ask`)，stdout 只输出 job-agent review_contract 接受的 JSON。
Python 3.9+、macOS、现有 Ego Lite 登录会话和已安装的 `agy` CLI 是运行前提。

```sh
install -m 755 scripts/agy-ask scripts/grok-ask scripts/cross-review "$HOME/.local/bin/"
python3 -m unittest discover -s scripts/tests -v
cross-review /tmp '审查任务及完整公开 diff'
```

`agy-ask --no-tools <目录> "任务"`（或 `AGY_ASK_NO_TOOLS=1`）用于已含完整 diff 的审查。
它在临时空目录中运行，提示词禁止工具，会话级 deny 覆盖所有已文档化的权限动作，
并检查 stream-json：出现工具步骤、权限拒绝、失败状态或空回答时非零退出。
成功时只把最终 response 文本写到 stdout；诊断及稳定原因码写到 stderr。
`cross-review` 总是启用该模式。无工具模式不会读取传入目录，不能和 `--copy` 同用。

agy 当前没有经验证的 CLI 参数能从模型中移除全部工具；`tools: []` 仍会列出工具。
因此该开关是提示词约束 + 权限拒绝 + 结果检查，不声称工具定义完全不可见，
也不把它当作操作系统沙箱。未经权限保护的内部工具若仍被模型调用，本轮结果也会被拒绝。
普通 `agy-ask` 保留原有只读顾问和 `--copy` 接口，不自动启用无工具模式。

SSH 下仍借助临时 launchctl 作业访问桌面登录凭据；完成、超时及取消时 bootout。
不创建持久服务。禁止该桥接的 SSH 环境不要运行；本地桌面调用无需 launchctl。
包装器现在使用 Python 3.9+，与另外两个脚本一致。

## 显式结构化代码审查

`agy-ask --review-json <目录> "<含完整 diff 的代码审查任务>"` 启用无工具模式，并把审查
schema 交给 agy。只有同一调用中唯一的成功最终结果通过权限和工具检查后，才读取其
`structured_output`。如果结果未携带该字段，可以使用同一结果的 `response`，前提是它为
单一有效的审查 JSON 对象。字段存在却无效、JSON 含重复键或出现多个结果时，返回错误，
stdout 为空。下游仍须校验 findings 是否属于本次变更及 resolved 是否引用已知记录。

这个开关用于明确请求结构化代码审查的调用。普通 `agy-ask`、普通 `--no-tools` 以及
`cross-review` 的默认调用方式沿用各自现有输出约定。

## 数据边界

cross-review 和 grok-ask 的目录参数只为接口兼容，均不读取该目录。Grok 只提交任务文本，
不上传文件、不读取历史聊天、不点击账户设置或升级按钮。
Gemini 在新建的临时空目录中运行，避免读取 job-agent 的私有任务日志。
调用者必须仅在任务文本中提供已获授权的内容；不要把简历、日志、密钥放进提示词。
Grok 只提取回答正文，排除推理轨迹、界面工具栏和侧栏历史。

## 模型和超时

- `AGY_ASK_MODEL`：原样交给 agy-ask；其现有默认值为 `gemini-3.8-flash-high`。
- `GROK_ASK_MODEL`：匹配网页菜单项名称，例如 `Expert`（不区分大小写）。
  留空时按 Heavy、Expert 的顺序选可用推理模式；带“需要/requires/upgrade”的选项不点击。
  2026-11-30 实测当前订阅可用 Expert，Heavy 需要另一档订阅。
- `GROK_ASK_TIMEOUT`：正数秒，默认 600；也接受 `600s`。grok-ask 对整个 CLI 设截止时间。
- `AGY_ASK_TIMEOUT`：cross-review 的总时间预算，默认 600 秒（兼容 job-agent
  `600s` 环境变量格式）。Gemini CLI 最多使用预算减 15 秒（外层包装器限预算减 10 秒），Grok 使用剩余预算，
  并预留 5 秒给 JSON 输出。Grok 自身超时也会被剩余预算截短，避免被外层超时杀掉而无法降级。

## Gemini 退出码

| 退出码 | stderr 原因码 | 含义 |
| --- | --- | --- |
| 2 | argparse 用法诊断 | 参数、目录、超时配置非法 |
| 3 | `agy_permission_denied` / `agy_tools_forbidden` | 权限拒绝 / 无工具模式出现工具步骤 |
| 4 | `agy_empty_output` | SUCCESS 但无回答 |
| 5 | `agy_cli_failed` / `agy_bridge_failed` | CLI、状态或桌面桥接失败 |
| 6 | `agy_protocol_error` | 流式协议或结果数量错误 |
| 124 | `agy_timeout` | 包装器截止时间耗尽 |
| 128 + signal | `agy_cancelled` | 取消并清理 |

CLI 自身超时若先返回 ERROR，将以 `agy_cli_failed` 报出。
失败 stdout 为空；cross-review 会保留 Gemini 原因码，例如
`gemini_or_merge_failed:agy_permission_denied`，不再只报 ValueError。

## 网页与失败行为

grok-ask 使用唯一的 `grok-ask` Ego Lite 任务空间和同一标签页，每次从首页开始空对话。
每轮完成后保留该专用空间和结果页，用本地空间 ID 标记在下次调用中 claim/adopt；
并发调用通过本机文件锁拒绝。
用户接管时不会自动夺回控制。首次登录应在这个空间的 grok.com 完成；
登录/验证码需要人工操作时暂停，并输出 `grok_login_required`。

| 条件 | 行为 |
| --- | --- |
| Grok 未登录 | 非零退出，stderr `grok_login_required` |
| Grok 限流提示 | 非零退出，stderr `grok_rate_limited` |
| 网页选择器/结构/模型不可用、空间被接管 | 非零退出，stderr `grok_page_changed` |
| 超时 | 非零退出，stderr `grok_timeout` |
| Gemini 失败或 JSON 非法 | 整体非零退出，无 stdout |
| Grok 失败或 JSON 非法 | stderr 一行 `grok_skipped:<原因码>`；保留 Gemini findings |

JSON 可包在说明或代码块中，但必须只有一个完整对象。重复键、多个对象、
数组和非法契约拒绝。findings 按 path + line + title 去重，priority 数字越小越严重；
important 分类不会被 nit 降级。resolved 只保留两个模型的交集；Grok 失败时为空，
防止单模型误消除旧问题。合并后超过 30 条直接失败，禁止静默截断。
路径是否属于 supplied diff 和 resolved 是否属于 prior findings，仍由 job-agent 消费端校验。

只安装命令不会切换生产审查配置。支持 `ops.reviewers` 的 job-agent 应分别配置
Gemini（command 含 `--no-tools`，required=true）和 Grok（required=false），
保留 general/security 两个必需 Codex 审查器，prompt_mode 为 dir_arg。
旧版本可用 cross-review 作为 `ops.cross_reviewer.command`，保留 model 和其它门禁。
使用受保护的 settings 命令预览、确认、回读；具体运行时与模型可用性需另行验证。

## 本机规则同步（macOS）

在本机准备 `~/.codex/AGENTS.md`（含“# 全局工作约定”和“## 授权边界”），以及仅本机保存的 `~/.agents/prompts/pi-role.md` 和 `hermes-role.md`。运行 `python3 scripts/prompt-sync/install.py`，安装当前用户的 LaunchAgent，监视核心文件的实际路径和角色文件。切换软链目标后需要重新配置监视路径。

脚本生成同目录的 pi.md、hermes.md 和 `~/.cursor/rules/personal-core.mdc`。Pi 和 Hermes 的客户端入口分别指向 pi.md 和 hermes.md，需自行检查并配置链接。安装器不改其他客户端入口。检测到脚本、任务配置或生成文件有独立修改时停止，先备份、比较再更新。手动检查用 `python3 ~/.agents/prompts/refresh.py`，加 `--apply` 执行更新。停用用 `launchctl bootout gui/$(id -u)/local.xiaoliang.prompt-refresh`，并移走对应 LaunchAgents plist，保留已生成内容。
