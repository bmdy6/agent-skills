# MCP 接入目录（只收清单，不并源码）

所有自研 MCP 源码各自独立维护，本文件只作为跨客户端统一登记表。
**接入原则**：不要把全部 MCP 一股脑塞进每个客户端，默认只接 `core` 组；其余按场景按需加载，减少工具 schema 对上下文的挤占。

> 本仓公开，不包含公司内网地址、本机绝对路径或任何明文凭据。公司侧 MCP（`work` 组）与本机路径覆盖记录在 `~/.agents/private.md`。

---

## 1. `core` 组（个人高频，建议各客户端默认接入）

| 服务名 | 用途 | 仓库 / 来源 | 启动命令或端点 | 环境变量 / 凭据 | 最小只读验证 |
| --- | --- | --- | --- | --- | --- |
| `research` | 多渠道联网检索与链接原文抓取 | [bmdy6/research-mcp](https://github.com/bmdy6/research-mcp) | stdio：`<research-mcp>/.venv/bin/research-mcp mcp` | 可选 `RESEARCH_LOCAL_BROWSER` 等（见本机 `private.md`） | `research_list_channels` |
| `knowledge` | 个人/分 scope 知识库检索与受保护维护 | [bmdy6/knowledge-mcp](https://github.com/bmdy6/knowledge-mcp) | stdio：`uv --directory <knowledge-mcp> run knowledge-mcp` | `KNOWLEDGE_MCP_ROOT` | 列出知识库目录或检索 1 条已知笔记 |
| `mac-doctor` | macOS 内存、存储、硬件体检与可回滚清理计划 | [bmdy6/mac-doctor-mcp](https://github.com/bmdy6/mac-doctor-mcp) | stdio：`uvx --from git+https://github.com/bmdy6/mac-doctor-mcp mac-doctor-mcp` | 无 | `inspect_hardware` |
| `footage` | 视频素材检索、配音试听与分镜素材库 | [bmdy6/footage-mcp](https://github.com/bmdy6/footage-mcp) | stdio：`uvx --from git+https://github.com/bmdy6/footage-mcp --with 'mcp>=1.0,<3' footage-mcp mcp` | 可选 `PIXABAY_API_KEY` | `footage_credits` |
| `zhiyin` | 本地微信/聊天记录语义搜索与联系人线索 | [bmdy6/zhiyin](https://github.com/bmdy6/zhiyin) | stdio：`<zhiyin>/.venv/bin/zhiyin-mcp --index-dir <index> --model-cache <cache>` | `ZHIYIN_STATE_DIR` | `list_chats` |
| `visionary` | 图片生成、任务查询与风格管理 | [bmdy6/visionary](https://github.com/bmdy6/visionary) | stdio：`<visionary>/.venv/bin/python <visionary>/mcp/src/visionary_mcp/server.py` | `VISIONARY_URL` | `list_styles` |

---

## 2. `optional` 组（按场景接入）

| 服务名 | 用途 | 仓库 / 来源 | 启动命令或端点 | 环境变量 / 凭据 | 最小只读验证 |
| --- | --- | --- | --- | --- | --- |
| `job-agent` | 岗位库、JD 汇总、简历扩写与打招呼 | [bmdy6/job-agent-mcp](https://github.com/bmdy6/job-agent-mcp) | stdio：`<job-agent-runtime>/.venv/bin/python <job-agent-runtime>/mcp/server.py` | `JOB_AGENT_HOME`、`JOB_AGENT_CALLER` | 查询岗位列表 |
| `repo-tutor` | 仓库拓扑扫描与源码导读课程校验 | [bmdy6/repo-tutor](https://github.com/bmdy6/repo-tutor) | stdio：`uvx --from git+https://github.com/bmdy6/repo-tutor repo-tutor-mcp` | 无 | `scan_repository` |
| `exa` | 全网搜索与网页正文抓取 | 公开远程服务 | Streamable HTTP：`https://mcp.exa.ai/mcp` | 无（公开端点） | `web_search_exa` |
| `openaiDeveloperDocs` | OpenAI 官方文档检索与 API 规范查询 | OpenAI 官方 | Streamable HTTP：`https://developers.openai.com/mcp` | 无 | `list_openai_docs` |
| `linear` | Linear Issue、项目与文档管理 | Linear 官方 | Streamable HTTP：`https://mcp.linear.app/mcp` | 各客户端独立 OAuth 授权，勿跨端复制 Token | `get_workspace` |

---

## 3. `work` 组与私有服务

涉及公司内网端点、个人线上域名或私密参数的 MCP 不写入本公开文件，统一维护在本机 `~/.agents/private.md` 中，凭据值统一由 `ai-vault` 或客户端自身 OAuth 管理。

## 4. 新 AI 接入时的三条铁律

1. 配置文件**增量更新**，不要覆盖客户端已有配置；
2. 不要因为某个 MCP 有 `uvx` 或远程 URL 就跳过实调——必须完成 `tools/list` 和上表中的**最小只读验证**才算接通；
3. 客户端已通过官方插件自带同名服务时（如内置 Linear / OpenAI Docs），优先直接复用，不重复挂载。
