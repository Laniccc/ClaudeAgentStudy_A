# ClaudeAgent_A — 仓库说明

本仓库为 **语音鉴伪研究 Agent**（`Codex-agent-sdk` + DeepSeek）。

## Agent 运行时的项目记忆

Agent 的 `cwd` 为 **`workspace/`**，项目级 `AGENTS.md` 与 `.Codex/settings.json` 均在该目录：

- **`workspace/AGENTS.md`** — 数据集路径、实验约定、目录规范（**主记忆文件**）
- **`workspace/.Codex/settings.json`** — 项目级 Codex 设置

SDK 通过 `setting_sources=["project"]` **仅加载 workspace 内项目配置**，不合并用户全局 `~/.Codex`（除非你在 `.env` 中显式增加 `user` / `local`）。

## 快速入口

```bash
python run_asv_agent.py "xxx"
```

详见 [RUNBOOK.md](RUNBOOK.md)、[ARCHITECTURE.md](ARCHITECTURE.md)。

# 项目记忆

暂无固定实验约定。任务要求以每次对话为准。
