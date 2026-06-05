"""Domain knowledge tools for voice anti-spoofing research."""

from __future__ import annotations

from typing import Annotated

from claude_agent_sdk import tool

_DATASETS: dict[str, str] = {
    "asvspoof2015": """ASVspoof 2015：首届 ASV 防伪评测。
- 任务：检测 TTS/VC 合成语音 vs 真人
- 协议：训练/开发/评测划分，关注 HTER/EER
- 意义：建立标准化评测流程""",
    "asvspoof2017": """ASVspoof 2017：引入重放（replay）攻击。
- 子集：spoof + replay
- 指标：EER、攻击类型分析""",
    "asvspoof2019": """ASVspoof 2019 LA/PA：逻辑访问 + 物理访问。
- LA：TTS/VC 算法合成
- PA：重放与传输信道
- 指标：EER、t-DCF（ASV 级联场景）""",
    "asvspoof2021": """ASVspoof 2021 DF/LA：深度伪造 + 逻辑访问。
- DF：深度伪造检测赛道
- LA：未知攻击泛化
- 强调跨域与未知 spoof 泛化""",
    "asvspoof2024": """ASVspoof 2024：持续演进的数据集与赛道（含 partial spoof 等方向）。
- 关注部分伪造、多场景鲁棒性
- 建议查阅官方 challenge 页面获取当年协议""",
    "wavefake": "WaveFake：多 TTS 引擎生成的假音频数据集，常用于检测器泛化研究。",
    "fakeavceleb": "FakeAVCeleb：音视频深度伪造数据集，适合多模态鉴伪与跨模态研究。",
    "partialspoof": "PartialSpoof / ASVspoof 5：部分时段伪造，检测局部拼接与边界效应。",
}

_METRICS = """## 常用评测指标

**EER (Equal Error Rate)**：FAR=FRR 时的错误率，越低越好。

**t-DCF (tandem Detection Cost Function)**：在 ASV 级联系统中衡量 CM 对整体代价的贡献；报告 min t-DCF。

**CLLR (Cross-Entropy / Log-Likelihood Ratio)**：分数校准质量，越接近 0 越好。

**AUC / DET 曲线**：整体区分能力与工作点权衡。

**Accuracy / F1**：需注意类别不平衡，防伪任务更常用 EER/t-DCF。

## 实验报告建议
- 报告开发集调参与评测集最终结果
- 注明分数融合（LLR 校准、ASV 先验）
- 对比官方 baseline 与相同前端/协议
"""


@tool(
    "get_dataset_info",
    "查询语音鉴伪常用数据集与评测协议要点。",
    {
        "dataset": Annotated[
            str,
            "数据集名称，如 asvspoof2019, asvspoof2021, wavefake, partialspoof",
        ],
    },
)
async def get_dataset_info(args: dict) -> dict:
    key = (args.get("dataset") or "").strip().lower().replace(" ", "").replace("-", "")
    aliases = {
        "asv2019": "asvspoof2019",
        "asv2021": "asvspoof2021",
        "asv2024": "asvspoof2024",
        "asv5": "partialspoof",
    }
    key = aliases.get(key, key)
    if key in _DATASETS:
        text = _DATASETS[key]
    else:
        available = ", ".join(sorted(_DATASETS))
        text = f"未找到 '{args.get('dataset')}'。可选: {available}"
    return {"content": [{"type": "text", "text": text}]}


@tool(
    "get_metric_guide",
    "获取语音鉴伪评测指标说明与实验报告要点。",
    {},
)
async def get_metric_guide(_args: dict) -> dict:
    return {"content": [{"type": "text", "text": _METRICS}]}


@tool(
    "suggest_experiment_checklist",
    "根据研究子方向生成实验设计检查清单。",
    {
        "focus": Annotated[
            str,
            "研究方向，如 front-end, graph_model, partial_spoof, cross-domain, multimodal",
        ],
    },
)
async def suggest_experiment_checklist(args: dict) -> dict:
    focus = (args.get("focus") or "general").strip().lower()
    templates = {
        "front-end": """## 前端/特征实验清单
- [ ] 统一采样率与 VAD 策略（16 kHz 常见）
- [ ] 对比 LFCC / CQCC / Mel / 预训练表征
- [ ] 固定后端分类器或轻量 CNN 以隔离前端收益
- [ ] 报告 ASVspoof 协议内 dev/eval EER""",
        "graph_model": """## 图模型（如 AASIST）清单
- [ ] 谱图时间-频率图构建与归一化
- [ ] 图节点/边定义与消融
- [ ] 与 LCNN/RawNet 基线同数据对比
- [ ] 可视化 attention / 显著区域""",
        "partial_spoof": """## 部分伪造清单
- [ ] 使用 PartialSpoof 或 ASVspoof 5 协议
- [ ] 帧级/段级标签与 segment-level 指标
- [ ] 边界检测与平滑策略
- [ ] 与整段伪造检测器对比""",
        "cross-domain": """## 跨域泛化清单
- [ ] 训练/测试域划分（设备、信道、语言）
- [ ] 域对抗或自适应方法
- [ ] 未知攻击类型评测
- [ ] 分数归一化与校准""",
        "multimodal": """## 多模态鉴伪清单
- [ ] 音视频对齐与同步
- [ ] 单模态 vs 融合消融
- [ ] FakeAVCeleb 等协议
- [ ] 计算开销与实时性""",
    }
    body = templates.get(
        focus,
        """## 通用鉴伪实验清单
- [ ] 明确任务：二分类 CM / 段级检测 / 开放集
- [ ] 数据集与官方划分
- [ ] 预处理：采样率、归一化、增强策略
- [ ] 主指标：EER + min t-DCF（若适用）
- [ ] 基线复现与显著性说明
- [ ] 可复现：随机种子、代码与配置存档""",
    )
    return {"content": [{"type": "text", "text": body}]}


DOMAIN_TOOLS = [get_dataset_info, get_metric_guide, suggest_experiment_checklist]
