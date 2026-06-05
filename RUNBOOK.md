# 语音鉴伪研究 Agent — Runbook

本文档说明如何在本项目中安装、配置并运行 **ASV Research Agent**（基于 `claude-agent-sdk` + DeepSeek API），以及如何传入 PDF、图片与链接。

---

## 1. 概述

| 项目 | 说明 |
|------|------|
| 入口脚本 | `run_asv_agent.py` |
| 核心包 | `asv_agent/` |
| 模型 | DeepSeek（通过 Anthropic 兼容 API） |
| 工作目录 | `workspace/`（Agent 读写文件的 cwd） |
| 附件暂存 | `workspace/uploads/` |

Agent 面向 **语音鉴伪 / 深度伪造检测 / ASVspoof** 等研究任务，可自动选用内置工具（Read、Grep、WebSearch 等）与鉴伪专用 MCP 工具（PDF 提取、数据集说明等）。

---

## 2. 环境要求

- **Python** 3.10+
- **操作系统**：Windows / macOS / Linux（本项目在 Windows 上开发与测试）
- **网络**：可访问 `https://api.deepseek.com`
- **DeepSeek API Key**：在 [DeepSeek 开放平台](https://platform.deepseek.com/) 申请

`claude-agent-sdk` 会自带 Claude Code CLI，一般无需单独安装。

---

## 3. 安装

在项目根目录执行：

```bash
cd "E:\学习文件\研究生\就业\Agent学习\ClaudeAgent_A"

# 建议使用虚拟环境
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
```

依赖包括：`claude-agent-sdk`、`python-dotenv`、`pypdf`、`requests`、`pillow`。

---

## 4. 配置

### 4.1 创建 `.env`

```bash
copy .env.example .env
```

编辑 `.env`，至少设置：

```env
DEEPSEEK_API_KEY=sk-xxxxxxxx
DEEPSEEK_MODEL=deepseek-chat
ASV_AGENT_MAX_TURNS=30
```

| 变量 | 必填 | 说明 |
|------|------|------|
| `DEEPSEEK_API_KEY` | 是 | DeepSeek API 密钥 |
| `DEEPSEEK_MODEL` | 否 | 默认 `deepseek-chat` |
| `DEEPSEEK_FAST_MODEL` | 否 | 快速模型别名，默认同 `DEEPSEEK_MODEL` |
| `ANTHROPIC_API_KEY` | 否 | 若未设 `DEEPSEEK_API_KEY`，可当作备用密钥名 |
| `ANTHROPIC_BASE_URL` | 否 | 默认 `https://api.deepseek.com/anthropic` |
| `ASV_AGENT_MAX_TURNS` | 否 | Agent 最大轮次，默认 `30` |

**安全提示**：不要将 `.env` 提交到 Git（已在 `.gitignore` 中忽略）。

### 4.2 验证配置

```bash
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print('KEY set:', bool(os.getenv('DEEPSEEK_API_KEY')))"
```

---

## 5. 基本使用

### 5.1 纯文本任务

```bash
python run_asv_agent.py "综述 ASVspoof 2021 DF 赛道最近几年的主流方法，并找出可继续降低EER的创新之处。要求寻找在ASVspoof 2019LA上进行训练，ASVspoof 2021 DF上进行评估的研究。要求研究为近三年来的研究"
```

终端会流式打印 Agent 回复；结束时显示 `--- 完成: success ---` 等状态。

### 5.2 查看帮助

```bash
python run_asv_agent.py --help
```

### 5.3 从标准输入读取长任务

```bash
python run_asv_agent.py -i
```

在终端输入多行任务说明后：

- **Windows**：`Ctrl+Z`，再按回车  
- **macOS / Linux**：`Ctrl+D`

可与开头的 `query` 参数拼接使用：

```bash
python run_asv_agent.py "请按以下要求完成：" -i
```

### 5.4 限制 Agent 轮次

```bash
python run_asv_agent.py "设计实验方案" --max-turns 15
```

或在 `.env` 中设置 `ASV_AGENT_MAX_TURNS`。

### 5.5 会话与跨对话上下文（对齐 Claude Code）

与 Claude Code 一致，会话由 **workspace** 作为 `cwd` 管理。

### 5.5.1 项目级记忆（CLAUDE.md + setting_sources）

Agent **默认只加载本项目 workspace 内配置**，不合并用户全局 `~/.claude`（行为透明、可复现）。

| 文件 | 作用 |
|------|------|
| `workspace/CLAUDE.md` | **主记忆**：数据集路径模板、实验约定、目录规范、子代理分工 |
| `workspace/.claude/settings.json` | 项目级 Claude Code 设置（权限等） |
| `CLAUDE.md`（仓库根） | 说明入口；运行时记忆以 `workspace/CLAUDE.md` 为准 |

**首次使用请编辑** `workspace/CLAUDE.md` 第 2 节，填写本机 ASVspoof 等数据集根路径。

**环境变量**（`.env`）：

```env
ASV_SETTING_SOURCES=project
```

| 取值 | 行为 |
|------|------|
| `project`（**默认**） | 仅 `workspace/CLAUDE.md` + `workspace/.claude/*` |
| `project,local` | 另加载 `workspace/.claude/settings.local.json`（本地覆盖，勿提交） |
| `project,local,user` | 再合并用户全局设置（与隔离目标相悖，一般不推荐） |
| `none` | 不加载 CLAUDE.md / 项目 settings |

本地覆盖示例（可选，已 gitignore）：

```bash
# workspace/.claude/settings.local.json — 仅本机生效
```

### 5.5.2 跨对话会话命令

| 能力 | 命令 | 说明 |
|------|------|------|
| 单次问答 | `python run_asv_agent.py "问题"` | 默认新会话；结束时会将 `session_id` 写入 `workspace/.session/last.json` |
| 续接上次（Claude 侧） | `python run_asv_agent.py --continue "后续问题"` | 恢复 **本 workspace 最近一次** Claude 会话 |
| 续接指定会话 | `python run_asv_agent.py --resume <uuid> "问题"` | 按 session ID 恢复 |
| 续接本地记录 | `python run_asv_agent.py --resume-last "问题"` | 使用 `last.json` 中的 ID |
| 强制新会话 | `python run_asv_agent.py --new "问题"` | 忽略 continue / resume-last |
| 分叉会话 | `python run_asv_agent.py --continue --fork "新方向"` | 在旧上下文上 fork 出新 session |
| 同进程多轮 | `python run_asv_agent.py --chat` | 交互模式；`/exit` 退出，`/usage` 看上下文占用 |
| 列出会话 | `python run_asv_agent.py --sessions` | 本地 history + Claude Code 工作区会话 |

**交互续聊示例：**

```bash
python run_asv_agent.py --chat --continue
# 首轮可直接带附件
python run_asv_agent.py --chat --pdf paper.pdf "先读这篇再讨论"
```

**环境变量：**

| 变量 | 默认 | 说明 |
|------|------|------|
| `ASV_SYSTEM_PROMPT_MODE` | `preset` | `preset` = Claude Code 预设 + 领域 append；`plain` = 仅领域 prompt |
| `ASV_SETTING_SOURCES` | `project` | 仅加载 `workspace/CLAUDE.md` 与项目 `.claude/` |

---

## 6. 传入 PDF、图片与链接

附件通过 **命令行参数** 传入；程序会将文件复制到 `workspace/uploads/`，并在 prompt 中告知 Agent 使用对应工具读取。

### 6.1 PDF

```bash
python run_asv_agent.py "总结方法、数据集与主要指标" --pdf "E:\papers\aasist.pdf"
```

- 支持 **绝对路径** 或 **相对当前目录** 的路径  
- `--pdf` 可重复： `--pdf a.pdf --pdf b.pdf`  
- Agent 通过工具 `extract_pdf_text` 提取正文（默认最多 80 页）

### 6.2 图片

```bash
python run_asv_agent.py "分析 Mel 谱图是否存在拼接或伪造痕迹" --image ".\figures\mel.png"
```

- 支持格式：`.png` `.jpg` `.jpeg` `.webp` `.gif` `.bmp`  
- `--image` 可重复传入多张  
- 流程：`get_image_info` 获取元数据 → 内置 **Read** 工具做内容分析（谱图、ROC、架构图等）

### 6.3 网页链接

```bash
python run_asv_agent.py "概括该页面的评测说明" --url "https://www.asvspoof.org/"
```

- `--url` 可重复  
- 仅支持 `http://` / `https://`  
- 若链接直接指向 PDF，Agent 会提示改用 `--pdf` 或先下载到 `workspace/uploads/`

### 6.4 组合示例

```powershell
python run_asv_agent.py "对比论文与实验图，写一份 Markdown 报告" `
  --pdf ".\docs\paper.pdf" `
  --image ".\figures\eer_curve.png" `
  --image ".\figures\spectrogram.png" `
  --url "https://www.asvspoof.org/"
```

### 6.5 手动放置文件（可选）

不通过参数也可：将文件放入 `workspace/uploads/`，在任务描述中写明路径，例如：

```bash
python run_asv_agent.py "请读取 workspace/uploads/paper.pdf，写 500 字中文摘要"
```

推荐使用 `--pdf` / `--image`，路径会自动复制并写入 prompt，更稳定。

---

## 7. 工具一览

Agent 根据任务自动选工具；下表供查阅与写 prompt 时参考。

### 7.1 内置工具（Claude Code）

| 工具 | 典型用途 |
|------|----------|
| Read | 读代码、配置、**图片文件** |
| Write / Edit | 写报告、改脚本 |
| Glob / Grep | 在 `workspace/` 内搜索 |
| WebSearch / WebFetch | 检索论文、官网、文档 |
| Bash | 运行实验脚本（需自行保证命令安全） |

工作目录 `cwd` 固定为 **`workspace/`**，生成文件一般应落在此目录下。

### 7.2 鉴伪专用 MCP 工具（`asv_research`）

| 工具名 | 作用 |
|--------|------|
| `extract_pdf_text` | 从 PDF 提取文本 |
| `get_image_info` | 图片尺寸、格式等元数据 |
| `fetch_url_content` | 抓取网页正文（HTML 转文本） |
| `get_dataset_info` | ASVspoof / WaveFake 等数据集说明 |
| `get_metric_guide` | EER、t-DCF、CLLR 等指标说明 |
| `suggest_experiment_checklist` | 按方向生成实验检查清单 |

在 prompt 中引用时，完整名称为 `mcp__asv_research__<工具名>`（一般无需手写，CLI 附件说明已包含）。

---

## 8. 常见研究任务示例

```bash
# 文献综述
python run_asv_agent.py "ASVspoof 2019 LA 与 2021 LA 的协议差异，表格对比" --pdf review.pdf

# 实验设计
python run_asv_agent.py "以 AASIST 为基线，设计跨域泛化实验，给出检查清单" 

# 结果解读
python run_asv_agent.py "根据图中 DET 曲线讨论工作点选择" --image det.png

# 指标说明
python run_asv_agent.py "解释 min t-DCF 在 ASV 级联中的含义，并说明报告注意事项"

# 代码辅助（输出写到 workspace）
python run_asv_agent.py "在 workspace 下写一个简单的 LFCC 提取脚本骨架，带注释"
```

在 query 中可指定输出格式，例如：「用 Markdown」「中英双语」「只给 LaTeX 表格」等。

---

## 9. 目录结构

详见 **[ARCHITECTURE.md](ARCHITECTURE.md)**。概要：

```
ClaudeAgent_A/
├── run_asv_agent.py           # CLI 入口
├── ARCHITECTURE.md            # 分层架构说明
├── RUNBOOK.md
├── asv_agent/
│   ├── application/           # 应用编排 (ResearchAgentService, cli)
│   ├── context/               # 上下文 (input, prefetch, session)
│   ├── core/                  # SDK 选项、hooks、流式输出
│   ├── domain/                # 提示词、子代理
│   ├── tools/                 # MCP 工具与 registry
│   └── settings.py            # 环境配置
└── workspace/                 # Agent cwd + CLAUDE.md
```

旧路径 `config.py`、`runner.py` 等仍可用，仅为兼容 re-export。

---

## 10. 在 Python 中调用（可选）

```python
import asyncio
from dotenv import load_dotenv
from asv_agent.config import SessionConfig
from asv_agent.input_handler import build_user_prompt
from asv_agent.runner import run_research_agent

load_dotenv()

async def main():
    prompt = build_user_prompt(
        "在上次讨论基础上补充实验细节",
        pdf_paths=["E:/papers/foo.pdf"],
    )
    outcome = await run_research_agent(
        prompt,
        max_turns=20,
        session=SessionConfig(continue_conversation=True),
    )
    print(outcome.session_id, outcome.text[:200])

asyncio.run(main())
```

---

## 11. 故障排查

| 现象 | 可能原因 | 处理 |
|------|----------|------|
| `未设置 DEEPSEEK_API_KEY` | `.env` 未创建或未加载 | 确认根目录有 `.env`，且已 `load_dotenv()` |
| `PDF（未找到）` | 路径错误 | 使用绝对路径或先 `dir` 确认文件存在 |
| API 401 / 认证失败 | Key 无效或多余空格 | 重新复制 Key，检查 `.env` 无引号包裹错误 |
| 轮次用尽仍不完整 | `max_turns` 太小 | 增大 `--max-turns` 或 `ASV_AGENT_MAX_TURNS` |
| 图片分析偏弱 | 当前链路为工具读图，非直连视觉 API | 在任务中要求 Agent 使用 Read 读取 `workspace/uploads/` 下路径 |
| PDF 乱码或为空 | 扫描版 PDF 无文本层 | 需 OCR 预处理，或换有文本层的 PDF |
| Bash 命令失败 | 环境缺少依赖 | 在 `workspace` 内自行安装所需 Python 包 |

查看更详细的 SDK 错误类型可参考 [claude-agent-sdk 文档](https://platform.claude.com/docs/en/agent-sdk/python)。

---

## 12. 其他脚本说明

| 文件 | 说明 |
|------|------|
| `agent.py` / `agent_simple.py` | 早期 Anthropic 官方 API 演示，**非**本鉴伪 Agent 入口 |
| `utils.py` | 演示用工具函数，与鉴伪 Agent 无关 |
| `upload_to_github.ps1` / `upload_to_github.sh` | 一键提交并推送到 GitHub |
| `setup_project_credentials.ps1` | 为本仓库单独配置 GitHub 凭据 |
| `set_project_pat.ps1` | 交互式写入本仓库 PAT（仅 `.git/credentials`） |
| `fix_github_auth.ps1` | 清除本仓库缓存的 GitHub 凭据 |

日常研究任务请统一使用 **`run_asv_agent.py`**。

---

## 13. 运维与安全建议

1. **密钥**：仅存放在 `.env`，不要写入代码或提交 Git。  
2. **附件**：`workspace/uploads/` 可能含论文与实验数据，注意磁盘与备份策略。  
3. **Bash 工具**：Agent 可在 `workspace` 下执行 shell；勿将 cwd 指向系统敏感目录。  
4. **费用**：每次任务消耗 DeepSeek API 额度，复杂任务与多轮工具调用会增加 token 用量。  
5. **结果校验**：涉及论文结论、数值指标时，应对照原文与官方 baseline，Agent 输出仅供研究辅助。

---

## 14. 上传项目到 GitHub

默认远程仓库：

**https://github.com/Laniccc/ClaudeAgentStudy_A.git**

分支：`main`。推送前请确认你有该仓库的 **write** 权限。

### 14.1 不会上传的内容

`.gitignore` 已排除敏感与本地文件，例如：

| 路径/模式 | 说明 |
|-----------|------|
| `.env` | DeepSeek API 密钥 |
| `workspace/uploads/*` | 用户上传的 PDF/图片（仅保留 `.gitkeep`） |
| `*.pat`、`github-pat.txt`、`*.gitcredentials` | 令牌或凭据文件 |
| `.venv/`、`__pycache__/` | 虚拟环境与缓存 |

运行上传脚本时若检测到本地存在 `.env`，会提示 **不会** 将其提交。

### 14.2 一键上传（推荐）

**Windows（PowerShell）**，在项目根目录：

```powershell
# 默认提交信息并 push
.\upload_to_github.ps1

# 自定义提交说明
.\upload_to_github.ps1 -Message "feat: add ASV research agent and runbook"

# 仅预览将执行的 git 命令，不真正提交/推送
.\upload_to_github.ps1 -DryRun
```

可选参数：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `-RemoteUrl` | `https://github.com/Laniccc/ClaudeAgentStudy_A.git` | 远程地址 |
| `-Branch` | `main` | 分支名 |
| `-Message` | `init: Claude Agent SDK project setup` | 提交说明 |
| `-DryRun` | — | 只打印命令，不执行 commit/push |

**macOS / Linux**：

```bash
bash upload_to_github.sh
bash upload_to_github.sh "feat: update runbook"
DRY_RUN=1 bash upload_to_github.sh    # 预览

# 可选环境变量
REMOTE_URL=https://github.com/Laniccc/ClaudeAgentStudy_A.git BRANCH=main bash upload_to_github.sh
```

脚本流程：`git init`（若无）→ 设置 `origin` → `git add -A` → `commit`（有变更时）→ `git push -u origin main`。

### 14.3 首次配置 GitHub 凭据（HTTPS + PAT）

GitHub 已不支持账户密码推送，需使用 **Personal Access Token（PAT）**。

1. 打开 [GitHub → Settings → Developer settings → Tokens](https://github.com/settings/tokens)  
2. **Generate new token (classic)**，勾选 **`repo`** 权限  
3. 复制生成的 Token（`ghp_...` 或 `github_pat_...`，只显示一次）

**方式 A：仅本仓库使用独立凭据（推荐，不影响其他项目）**

```powershell
.\setup_project_credentials.ps1
git push -u origin main
# 用户名: Laniccc
# 密码: 粘贴 PAT（不是 GitHub 网站登录密码）
```

**方式 B：PAT 只保存在 `.git/credentials`（完全与系统凭据管理器隔离）**

```powershell
.\setup_project_credentials.ps1 -UseLocalFile
# 或交互式写入（输入不回显）：
.\set_project_pat.ps1
git push -u origin main
```

**仅清除本仓库已缓存的错误凭据：**

```powershell
.\fix_github_auth.ps1
# 等价于: .\setup_project_credentials.ps1 -ClearOnly
```

清除后需重新 `git push` 并输入新 PAT。

### 14.4 推送失败：403 / 认证错误

| 现象 | 处理 |
|------|------|
| `403` / `Permission denied` | 运行 `.\fix_github_auth.ps1`，用新 PAT 重试 push |
| 用了网站登录密码 | 必须使用 PAT，见 14.3 |
| 凭据混用其他账号 | 使用 `setup_project_credentials.ps1` 为本仓库单独配置 |
| 手动删 Windows 凭据 | `cmdkey /delete:LegacyGeneric:target=git:https://github.com` 后重新 push |

`upload_to_github.ps1` 在检测到 403 时会打印上述修复步骤。

### 14.5 手动 Git 命令（可选）

若不使用脚本，可在项目根目录执行：

```bash
git remote add origin https://github.com/Laniccc/ClaudeAgentStudy_A.git
git add -A
git status
git commit -m "your message"
git push -u origin main
```

**切勿** `git add .env` 或任何含 API Key / PAT 的文件。

### 14.6 更换远程仓库

```powershell
.\upload_to_github.ps1 -RemoteUrl "https://github.com/<你的用户名>/<你的仓库>.git" -Message "init"
```

或：

```bash
git remote set-url origin https://github.com/<你的用户名>/<你的仓库>.git
```

---

## 15. 快速检查清单

- [ ] Python 3.10+ 已安装  
- [ ] `pip install -r requirements.txt` 成功  
- [ ] `.env` 中 `DEEPSEEK_API_KEY` 已填写  
- [ ] `python run_asv_agent.py "你好，请用一句话介绍 ASVspoof"` 能正常结束并打印 `session:`  
- [ ] `python run_asv_agent.py --continue "继续"` 或 `--chat` 能延续上下文  
- [ ] 需要附件时已使用 `--pdf` / `--image` / `--url`  
- [ ] 输出与生成文件在 `workspace/` 下查看  
- [ ] 上传 GitHub 前确认 `.env` 与 `workspace/uploads/` 未被 `git add`  
- [ ] 已配置 PAT 或已运行 `setup_project_credentials.ps1` / `set_project_pat.ps1`  
- [ ] `.\upload_to_github.ps1` 或 `bash upload_to_github.sh` 推送成功  

---

*文档版本：与当前仓库 `asv_agent` + `run_asv_agent.py` + GitHub 上传脚本实现一致。若 CLI 参数或环境变量有变更，以代码为准并同步更新本 Runbook。*
