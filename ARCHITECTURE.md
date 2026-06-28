# ASV Research Agent — 架构说明

对齐 [Claude Agent SDK for Python](https://platform.claude.com/docs/en/agent-sdk/python) 的分层方式：配置 → 选项构建 → 上下文组装 → SDK 客户端 → 应用编排。

## 分层图

```
┌─────────────────────────────────────────────────────────────┐
│  Presentation    run_asv_agent.py  →  application/cli.py    │
├─────────────────────────────────────────────────────────────┤
│  Application     ResearchAgentService (application/service)   │
├─────────────────────────────────────────────────────────────┤
│  Context         PromptAssembler, prefetch, session, files    │
├─────────────────────────────────────────────────────────────┤
│  Core            OptionsBuilder, hooks, ResponseStreamer      │
├─────────────────────────────────────────────────────────────┤
│  Domain          prompts, subagents (AgentDefinition)         │
├─────────────────────────────────────────────────────────────┤
│  Tools           registry + ingest/domain MCP tools         │
├─────────────────────────────────────────────────────────────┤
│  Settings        AppSettings (.env)                         │
├─────────────────────────────────────────────────────────────┤
│  Infrastructure  paths, workspace/CLAUDE.md, Claude Code CLI  │
└─────────────────────────────────────────────────────────────┘
```

## 目录职责

| 路径 | 层 | 职责 |
|------|-----|------|
| `run_asv_agent.py` | 入口 | 调用 `application.cli` |
| `asv_agent/application/` | 应用 | 编排单次/交互会话，校验 API Key |
| `asv_agent/context/` | 上下文 | 附件 staging、预摄取、会话 ID 登记 |
| `asv_agent/core/` | 核心 | `ClaudeAgentOptions`、Hooks、流式消息 |
| `asv_agent/domain/` | 领域 | 系统提示、子代理定义 |
| `asv_agent/tools/` | 工具 | MCP 注册表 + 鉴伪工具实现 |
| `asv_agent/settings.py` | 配置 | 环境变量 → `AppSettings` |
| `workspace/` | 运行时 | `cwd`、`CLAUDE.md`、`.claude/settings.json`、`uploads`、`notes`、`.session` |
| `CLAUDE.md`（仓库根） | 文档 | 指向 workspace 项目记忆，非 Agent cwd |

## 与 Claude 官方能力的对应

| Claude 能力 | 本项目实现 |
|-------------|------------|
| `ClaudeAgentOptions` | `core/options.py` → `OptionsBuilder` |
| `system_prompt` preset + append | `domain/prompts.py` + `ASV_SYSTEM_PROMPT_MODE` |
| `CLAUDE.md` / `setting_sources` | `workspace/CLAUDE.md` + `workspace/.claude/`；默认 `setting_sources=["project"]` |
| `mcp_servers` + SDK MCP | `tools/registry.py` + `ingest` / `domain` |
| `agents` + `Agent` 工具 | `domain/subagents.py`（含 `code` 子代理） |
| `allowed_tools` | `tools/registry.build_allowed_tools()` |
| `hooks` PreToolUse | `core/hooks.py`（Bash 路径守卫） |
| `resume` / `continue_conversation` | `core/types.SessionConfig` + CLI |
| `ClaudeSDKClient` 多轮 | `ResearchAgentService.run_chat()` |
| 会话列表 | `context/session.py` + `list_sessions()` |
| 附件上下文 | `context/prefetch.py` + `PromptAssembler` |

## 数据流（单次运行）

1. CLI 解析 → `UserRequest` + `SessionConfig`
2. `PromptAssembler`：staging → 可选预摄取 → 附件提示 → 最终 prompt
3. `OptionsBuilder`：Settings + Session + MCP + agents + hooks → `ClaudeAgentOptions`
4. `ClaudeSDKClient.query(prompt)` → `ResponseStreamer.consume()` → `RunOutcome`
5. `save_session(session_id)` 写入 `workspace/.session/`

## 扩展指南

- **新工具**：在 `tools/` 用 `@tool` 定义 → 注册到 `registry.create_mcp_server()`
- **新子代理**：在 `domain/subagents.py` 增加 `AgentDefinition`
- **新安全策略**：在 `core/hooks.py` 增加 `HookMatcher`
- **新业务用例**：在 `application/` 增加服务方法，避免改 CLI 核心逻辑

## 遗留兼容模块

以下文件仅 re-export，避免破坏旧 import：

`config.py`, `runner.py`, `input_handler.py`, `session.py`, `prompts.py`, `subagents.py`

新代码请直接使用分层路径（如 `asv_agent.application.service`）。

## Research Workflow State Layer

The project now has a lightweight persistence layer for the planned general
research assistant workflow. It does not replace the Claude SDK loop yet; it
wraps single-turn runs so each run can leave source cards, session snapshots,
verification reports, and final-answer artifacts.

- `core/state.py`: storage-friendly dataclasses for `ResearchState`, `Source`,
  `Evidence`, `Artifact`, and `VerificationReport`.
- `core/workflow.py`: minimal `ResearchWorkflow` with `start()` and `finish()`.
- `context/source_registry.py`: registers PDF, image, URL, GitHub URL, and local
  directory sources as JSON source cards.
- `context/evidence_store.py`: saves JSONL evidence, session snapshots, and
  generated artifacts.
- `workspace/.research/`: runtime state directory. It is ignored by Git.

Single-turn data flow is now:

```text
UserRequest
  -> ResearchWorkflow.start()
  -> SourceRegistry source cards
  -> PromptAssembler
  -> ClaudeSDKClient
  -> ResponseStreamer
  -> ResearchWorkflow.finish()
  -> EvidenceStore session/artifact/verification files
```
