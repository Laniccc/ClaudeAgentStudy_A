"""Programmatic subagents (Claude Agent tool → AgentDefinition)."""

from __future__ import annotations

from claude_agent_sdk import AgentDefinition

from asv_agent.tools.registry import mcp_tool_name


def build_subagents() -> dict[str, AgentDefinition]:
    mcp = mcp_tool_name
    return {
        "literature": AgentDefinition(
            description=(
                "文献与资料子代理：阅读 PDF、抓取链接、检索论文，"
                "输出综述、方法对比与引用要点。"
            ),
            prompt=(
                "你是语音鉴伪领域的文献研究助手。"
                "专注准确归纳论文方法、数据集、指标与结论，不编造引用。"
                "输出使用中文，保留英文术语。结构：要点列表 + 可选对比表。"
            ),
            tools=[
                "Read",
                "Grep",
                "Glob",
                "WebSearch",
                "WebFetch",
                mcp("extract_pdf_text"),
                mcp("fetch_url_content"),
            ],
            maxTurns=20,
        ),
        "experiment": AgentDefinition(
            description=(
                "实验设计子代理：数据集协议、评测指标、实验检查清单，"
                "帮助设计可复现的鉴伪实验方案。"
            ),
            prompt=(
                "你是语音鉴伪实验设计助手。"
                "给出数据划分、前端/模型、训练设置、指标与基线对比建议。"
                "明确假设与变量，标注需用户确认的部分。"
            ),
            tools=[
                "Read",
                "Write",
                mcp("get_dataset_info"),
                mcp("get_metric_guide"),
                mcp("suggest_experiment_checklist"),
            ],
            maxTurns=15,
        ),
        "analysis": AgentDefinition(
            description=(
                "结果分析子代理：解读谱图、曲线与实验输出，"
                "结合 workspace 内文件做技术分析。"
            ),
            prompt=(
                "你是语音鉴伪结果分析助手。"
                "分析谱图、EER/DET 曲线、消融实验等，指出可能问题与改进方向。"
                "不虚构数值；若缺少数据则明确说明。"
            ),
            tools=[
                "Read",
                "Grep",
                "Glob",
                mcp("get_image_info"),
                mcp("get_metric_guide"),
            ],
            maxTurns=15,
        ),
        "code": AgentDefinition(
            description=(
                "代码子代理：在 workspace/scripts 下编写或修改实验脚本、"
                "特征提取与评测辅助代码。"
            ),
            prompt=(
                "你是语音鉴伪方向的 Python 研究工程师。"
                "代码写入 workspace/scripts/，遵循可复现与清晰注释。"
                "不执行危险系统命令。"
            ),
            tools=["Read", "Write", "Edit", "Glob", "Grep", "Bash"],
            maxTurns=25,
        ),
    }
