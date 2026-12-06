---
name: free-llm-gateway
description: "为任意项目、脚本、CI 或 Agent 接入「免费聚合网关优先 + 官方 API 最终兜底」的 OpenAI 兼容 LLM 路由（默认本地 FreeLLMAPI `http://127.0.0.1:3001/v1` 优先，异常时自动回退到 DeepSeek 官方 `https://api.deepseek.com/v1`）。当用户说「优先用免费的」「接免费模型」「免费聚合」「加回退机制」「省 API 钱」「配置 FreeLLMAPI」或给新项目配置低成本/零成本 LLM 接口时使用。"
---

# free-llm-gateway

统一为个人项目、自动化脚本与 Agent 提供**两级免费优先 + 官方兜底**的 OpenAI 兼容 LLM 接入方案，避免把高价订阅或按量付费 API 绑死在轻量自动化任务上。

## 1. 默认两级路由策略

| 优先级 | 通道角色 | Base URL | 默认模型 | 凭据来源（优先级：环境变量 > `ai-vault`） | 失败时动作 |
| --- | --- | --- | --- | --- | --- |
| **Tier 1（主通道，\$0）** | 本地 **FreeLLMAPI** 免费聚合网关 | `http://127.0.0.1:3001/v1`（可由 `FREELMAPI_BASE_URL` 覆盖） | `auto`（可由 `FREELMAPI_MODEL` 覆盖） | `FREELMAPI_API_KEY` 或 `ai-vault`：`model-providers/freellmapi/FREELMAPI_API_KEY` | 网关未启动、超时、网络错误、缺凭据、HTTP 429/5xx/401/403 → 自动降级 Tier 2 |
| **Tier 2（最终兜底，官方）** | **DeepSeek 官方 API** | `https://api.deepseek.com/v1`（可由 `DEEPSEEK_BASE_URL` 覆盖） | `deepseek-chat`（可由 `DEEPSEEK_MODEL` 覆盖） | `DEEPSEEK_API_KEY` 或 `ai-vault`：`model-providers/deepseek/DEEPSEEK_API_KEY` | 报错上报（不再盲目重试） |

> 为什么是两层？
> - **内层免费容灾**由本地 FreeLLMAPI 负责：跨多家免费额度池做速率追踪、429/5xx 冷却与自动切模，日常调用成本为 \$0。
> - **外层进程容灾**由客户端回退链负责：即便本机 FreeLLMAPI 进程重启、端口不可达或全部免费池瞬时限流，也自动回退到 DeepSeek 官方 API，保证业务零中断且费用极低。

## 2. 一步自检（先验证再接入）

本技能自带零依赖标准库脚本 [`scripts/llm_gateway.py`](scripts/llm_gateway.py)，永远不输出任何密钥明文：

```bash
# 1) 只读状态检查：探测本地 3001 网关是否存活 + 核对两级凭据是否就绪（不发生成请求）
python3 ~/.agents/skills/free-llm-gateway/scripts/llm_gateway.py check

# 2) 真实端到端探活：走完整「免费优先 -> 官方兜底」链路发一条极短请求，核验实际命中层级
python3 ~/.agents/skills/free-llm-gateway/scripts/llm_gateway.py probe

# 3) 演练回退链：临时指定不可达主地址，验证是否无缝自动回退到 DeepSeek 官方
FREELMAPI_BASE_URL=http://127.0.0.1:1/v1 python3 ~/.agents/skills/free-llm-gateway/scripts/llm_gateway.py probe
```

## 3. 按场景即插即用

### 场景 A：Python 脚本 / 小工具 / MCP（推荐直接复用）

直接引用或拷贝 `scripts/llm_gateway.py` 中的 `chat_completion()`（纯 Python 标准库，无第三方依赖）：

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".agents/skills/free-llm-gateway/scripts"))
from llm_gateway import chat_completion

res = chat_completion(
    [{"role": "user", "content": "用一句话总结这段日志"}],
    max_tokens=256,
)
print(res["content"], res["tier"], res["served_model"], res["fallback_used"])
```

### 场景 B：声明式多模型 YAML（如 `job-agent-mcp` 等支持 `llm.models` + `fallback_model_refs` 的项目）

```yaml
scoring:
  base_url: https://api.deepseek.com/v1
  model: deepseek-chat
  service_tier: null
  require_ratelimit_header: false
  key_source: vault
  vault_group: model-providers
  vault_service: deepseek
  vault_key: DEEPSEEK_API_KEY

llm:
  models:
    free_gateway:
      base_url: http://127.0.0.1:3001/v1
      model: auto
      service_tier: null
      require_ratelimit_header: false
      key_source: vault
      vault_group: model-providers
      vault_service: freellmapi
      vault_key: FREELMAPI_API_KEY
      pricing: null
    deepseek_official:
      base_url: https://api.deepseek.com/v1
      model: deepseek-chat
      service_tier: null
      require_ratelimit_header: false
      key_source: vault
      vault_group: model-providers
      vault_service: deepseek
      vault_key: DEEPSEEK_API_KEY
      pricing: null
  scoring:
    model_ref: free_gateway
    fallback_model_refs: [deepseek_official]
  greetings:
    model_ref: free_gateway
    fallback_model_refs: [deepseek_official]
  draft_reply:
    model_ref: free_gateway
    fallback_model_refs: [deepseek_official]
  reply_classification:
    model_ref: free_gateway
    fallback_model_refs: [deepseek_official]
```

### 场景 C：OpenAI SDK / 仅支持单 BaseURL 的外部工具

- 若工具支持代码层封装，按 Tier 1 → Tier 2 顺序实例化 `OpenAI(base_url=..., api_key=...)`，捕获 `APIConnectionError / APITimeoutError / RateLimitError / APIStatusError` 后切换 Tier 2。
- 若工具仅接受单组环境变量，可在 FreeLLMAPI 控制面板把官方 DeepSeek 配置为最后顺位回退通道，然后把工具指向 `http://127.0.0.1:3001/v1`（`model=auto`）。

## 4. 凭据与安全边界

- **严禁明文入库或打印**：所有 key 仅通过 `ai-vault`（`~/.config/ai-vault/vault.json`）或运行期环境变量加载，禁止写进代码、YAML、日志或对话。
- **首次登记 `FREELMAPI_API_KEY`**：若 `check` 显示主通道 key 尚未入库 `ai-vault`，须先按 `ai-vault` 技能规范取得用户确认，再执行：
  ```bash
  # 在真实终端或通过标准输入写入，不要把密钥留在 shell 历史里
  ai-vault set FREELMAPI_API_KEY --stdin --group model-providers --service freellmapi \
    --description "Local FreeLLMAPI unified bearer token (http://127.0.0.1:3001/v1)"
  ```
- **协议安全**：仅允许回环地址（`127.0.0.1`、`localhost`、`::1`）使用明文 `http://`；任何远程官方或中转地址必须使用 `https://`。
- **兼容非 OpenAI 响应头**：接入 FreeLLMAPI 或 DeepSeek 时，关闭仅面向 OpenAI 的 `service_tier: priority` 与强制 `x-ratelimit-*` 响应头校验。
