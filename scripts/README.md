# 网页交叉审查

`cross-review <目录> "<任务文本>"` 依次运行 Gemini (`agy-ask`) 和 Grok
(`grok-ask`)，stdout 只输出 job-agent review_contract 接受的 JSON。
Python 3.9+、macOS、现有 Ego Lite 登录会话和已安装的 `agy` CLI 是运行前提。

```sh
install -m 755 scripts/grok-ask scripts/cross-review "$HOME/.local/bin/"
python3 -m unittest discover -s scripts/tests -v
cross-review /tmp '审查任务及完整公开 diff'
```

`scripts/agy-ask` 是已有本机脚本的原样快照，用于版本留档。
已有安装无需覆盖。新机器上可单独安装它；其中 SSH 分支沿用原脚本的桌面会话
launchctl 桥接，新增两个脚本不会配置 launchd。不要在禁止该桥接的 SSH 环境运行它。

## 数据边界

目录参数只为接口兼容，两个新增脚本均不读取该目录。Grok 只提交任务文本，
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
  `ops/local.py` 传入的 `600s`）。Gemini CLI 最多使用预算减 15 秒（外层包装器限预算减 10 秒），Grok 使用剩余预算，
  并预留 5 秒给 JSON 输出。Grok 自身超时也会被剩余预算截短，避免被外层超时杀掉而无法降级。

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

只安装命令不会切换生产审查配置。实际切换需要把 `ops.cross_reviewer.command`
改成 cross-review 的绝对路径数组，保留 model 和其它门禁，另行验证。
