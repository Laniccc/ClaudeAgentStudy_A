# 语音鉴伪研究 — 项目记忆（CLAUDE.md）

本文件是 **Claude Code 项目级记忆**：Agent 的 `cwd` 为本目录（`workspace/`），通过 `setting_sources=["project"]` 加载。  
请勿写入 API 密钥；数据集与 checkpoint 仅记录**路径说明**。

---

## 1. 目录规范

| 路径 | 用途 | 是否提交 Git |
|------|------|----------------|
| `uploads/` | 用户 PDF、谱图、曲线等附件 | 否（仅 `.gitkeep`） |
| `notes/` | 综述、实验记录、Markdown / LaTeX 草稿 | 可选提交摘要 |
| `scripts/` | 特征提取、训练、评测辅助脚本 | 建议提交 |
| `.session/` | 会话 ID 索引（`last.json`、`history.json`） | 否 |
| `../Results_output/` | 运行产物、对话导出（若用户使用） | 按项目约定 |

**原则**：大文件（wav、checkpoint、完整数据集）不入库；在 notes 或回复中写清**绝对路径**。

---

## 2. 数据集路径（请按本机修改）

在下方填写你的本地路径，Agent 读写实验方案时应引用此处，而非臆造路径。

```text
# ASVspoof（示例，请改成你的目录）
ASVSPOOF2019_LA_ROOT=
ASVSPOOF2021_LA_ROOT=
ASVSPOOF2021_DF_ROOT=
ASVSPOOF2024_ROOT=

# 其他常用
WAVEFAKE_ROOT=
FAKEAVCELEB_ROOT=
PARTIALSPOOF_ROOT=

# 自建 / 实验室共享盘（可选）
LAB_AUDIO_POOL=
LAB_CHECKPOINT_DIR=
```

未配置时：在实验方案中列出「待用户填写路径」，不要编造已下载的数据位置。

---

## 3. 实验约定

### 3.1 音频与特征

- 默认采样率：**16 kHz**（除非论文/protocol 另有说明）。
- 常用前端：LFCC、CQCC、Log-Mel / Mel 谱图；深度学习基线可参考 AASIST、RawNet2/3、Conformer。
- 增强与 VAD 策略须在实验记录中**固定并写明**，便于复现。

### 3.2 评测指标（报告优先级）

| 场景 | 主指标 | 备注 |
|------|--------|------|
| ASVspoof LA/DF 等 | **EER**、**min t-DCF** | 注明官方划分 dev/eval |
| 分数校准分析 | CLLR | 越接近 0 越好 |
| 类别不平衡二分类 | 辅以 F1 / AUC | 不能替代 t-DCF 级联场景 |

引用结果时必须标注：**数据集年份、赛道（LA/PA/DF）、协议版本**。

### 3.3 实验记录模板（写入 `notes/`）

建议使用文件名：`notes/exp_YYYYMMDD_<简短主题>.md`，包含：

1. 目标与假设  
2. 数据与划分（路径见上文 §2）  
3. 模型 / 前端 / 训练超参  
4. 主指标与基线对比  
5. 结论与待办（含「待核实」项）

### 3.4 代码与脚本

- 新脚本放在 `scripts/`，入口清晰、依赖写入项目根 `requirements.txt`（或 `scripts/requirements-*.txt`）。
- 长训练命令写入 notes，Bash 仅在 `workspace` 范围内执行。

---

## 4. 子代理委派

| 子代理 | 适用任务 |
|--------|----------|
| `literature` | PDF、链接、检索、综述 |
| `experiment` | 协议、指标、实验清单 |
| `analysis` | 谱图、EER/DET 曲线、结果解读 |
| `code` | `scripts/` 下实现与修改 |

简单问答由主会话直接完成，无需委派。

---

## 5. 输出与语言

- 默认 **中文**，保留英文术语（EER、ASVspoof、t-DCF 等）。
- 长报告：**先写 `notes/*.md`，再在对话中给摘要**。
- 不编造论文数值、表格或引用；缺失处标注「待核实」。

---

## 6. 与仓库根目录的关系

- 仓库根：`../`（含 `run_asv_agent.py`、`asv_agent/`、`RUNBOOK.md`）。
- Agent **运行时工作区为本目录**；根目录 `CLAUDE.md`（若存在）仅作仓库说明，**以本文件为准**。
