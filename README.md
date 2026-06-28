# Research Assistant Agent

本项目是一个基于 `claude-agent-sdk` 与 DeepSeek 兼容 API 的科研助手 Agent。项目最初面向语音鉴伪与 ASVspoof 研究任务，目前正在重构为更通用的科研工作流助手：能够读取用户提供的论文 PDF、网页链接、GitHub 仓库和本地项目文件夹，并围绕用户目标完成资料整理、文献分析、项目理解、实验设计和方案生成。

## 当前定位

Agent 的核心目标不是只给出一次性回答，而是沉淀可追踪的科研过程：

```text
用户问题
  -> 资料登记
  -> 轻量扫描
  -> 任务理解
  -> 证据获取
  -> 分析综合
  -> 输出方案
  -> 结果校验
  -> 状态保存
```

当前版本已经保留原 ASV 研究助手能力，并新增第一轮通用科研状态层：

- `ResearchState`：记录一次科研任务的状态、资料、计划、证据和产物。
- `SourceRegistry`：把 PDF、图片、URL、GitHub URL、本地目录统一登记为 source card。
- `EvidenceStore`：保存证据、最终回答、会话快照和轻量 verification report。
- `ResearchWorkflow`：在现有 Claude SDK 单轮调用外包一层持久化流程。

## 功能概览

- 阅读和整理论文 PDF。
- 抓取和总结网页资料。
- 登记 GitHub 仓库 URL，作为待分析资料源。
- 扫描本地项目文件夹，生成轻量目录画像。
- 调用领域子代理完成文献、实验、结果分析和代码辅助任务。
- 使用 MCP 工具提取 PDF 文本、读取图片元数据、获取 URL 内容。
- 在 `workspace/.research/` 中保存运行状态、资料卡和输出产物。

## 快速开始

### 1. 安装依赖

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. 配置 API Key

复制环境变量模板：

```powershell
copy .env.example .env
```

至少填写：

```env
DEEPSEEK_API_KEY=sk-你的密钥
DEEPSEEK_MODEL=deepseek-chat
```

默认 API base URL 为：

```env
ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic
```

### 3. 运行 Agent

```powershell
python run_asv_agent.py "总结 ASVspoof 2021 LA 的主流方法"
```

传入 PDF：

```powershell
python run_asv_agent.py "总结这篇论文的方法、实验和局限" --pdf "E:\papers\paper.pdf"
```

传入网页：

```powershell
python run_asv_agent.py "整理这个项目页面的核心信息" --url "https://example.com"
```

登记 GitHub 仓库：

```powershell
python run_asv_agent.py "分析这个仓库的研究价值和复现路径" --repo "https://github.com/user/repo"
```

扫描本地项目文件夹：

```powershell
python run_asv_agent.py "理解这个项目结构，并给出改造建议" --local-dir "E:\projects\demo"
```

交互模式：

```powershell
python run_asv_agent.py --chat
```

继续上次会话：

```powershell
python run_asv_agent.py --continue "基于上次讨论继续补充实验方案"
```

## 目录结构

```text
ClaudeAgent_A/
  run_asv_agent.py              # CLI 入口
  asv_agent/
    application/                # 应用编排层
    context/                    # 输入装配、资料登记、证据存储、会话管理
    core/                       # SDK options、hooks、streaming、状态模型、workflow
    domain/                     # 领域 prompt 与子代理定义
    tools/                      # MCP 工具注册与实现
  workspace/
    uploads/                    # 用户上传文件暂存
    notes/                      # 研究笔记
    scripts/                    # Agent 生成脚本
    .research/                  # 运行时科研状态，已被 Git 忽略
```

## 研究状态文件

单轮运行后，Agent 会在 `workspace/.research/` 下保存运行状态：

```text
workspace/.research/
  sources/                      # source card JSON
  evidence/                     # evidence JSONL
  artifacts/                    # final answer 等产物
  sessions/                     # ResearchState 快照
```

这些文件属于本地运行产物，默认不会提交到 GitHub。

## 核心模块

| 模块 | 作用 |
| --- | --- |
| `asv_agent.core.state` | 定义 `ResearchState`、`Source`、`Evidence`、`Artifact` 等数据模型 |
| `asv_agent.core.workflow` | 包装单轮运行，负责开始和结束时保存科研状态 |
| `asv_agent.context.source_registry` | 登记 PDF、图片、URL、GitHub URL、本地目录 |
| `asv_agent.context.evidence_store` | 保存证据、产物、状态快照和 verification report |
| `asv_agent.context.input` | 组装用户 prompt 与附件提示 |
| `asv_agent.core.options` | 构造 `ClaudeAgentOptions` |
| `asv_agent.core.hooks` | 工具调用安全策略 |
| `asv_agent.tools.*` | MCP 工具实现 |

## 子代理

当前保留的子代理包括：

- `literature`：文献阅读、资料整理、方法对比。
- `experiment`：实验设计、数据集与指标建议。
- `analysis`：结果分析、曲线和图像解释。
- `code`：研究脚本和项目代码辅助。

后续会进一步拆分为更通用的科研多代理结构，例如 `planner`、`paper_reader`、`repo_analyst`、`synthesizer`、`verifier`。

## 安全与约束

- `.env`、PAT、Git credentials 不应提交。
- `workspace/uploads/` 和 `workspace/.research/` 是本地运行数据，默认被忽略。
- Bash 工具有 workspace 保护 hook，避免明显危险的系统路径操作。
- 涉及论文结论、指标数值和引用时，应以原文、官方文档或实验结果为准。

## 当前开发路线

已完成：

- 第一版科研状态链数据模型。
- source registry。
- evidence/artifact/session 持久化。
- `--repo` 与 `--local-dir` CLI 参数。
- 单轮 workflow 状态保存。

下一步计划：

- GitHub 仓库 clone / zip 下载到受控目录。
- 本地项目深度扫描与入口识别。
- PDF 分块、章节识别和论文元数据抽取。
- 证据库查询工具与引用管理。
- 更严格的 pre-final verifier。
- 将 ASV 专用能力拆成可插拔 domain。

## 参考文档

- [ARCHITECTURE.md](ARCHITECTURE.md)
- [RUNBOOK.md](RUNBOOK.md)
- [AGENTS.md](AGENTS.md)
