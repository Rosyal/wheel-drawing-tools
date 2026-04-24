# -*- coding: utf-8 -*-
"""
钢轮图纸常用参数：识图时必须逐项确认的结构（与识图参数确认清单.md 一致）。
"""
import json
from typing import Dict, Any, List

# 用户定义的常用参数键（顺序固定，便于导出与核对）
CHECKLIST_KEYS: List[str] = [
    "材质",
    "颜色",
    "偏距",
    "轴管尺寸_外径_内径_长度_mm",
    "左_右轴承档",
    "轴承",
    "油封",
    "防尘盖",
    "键槽",
    "黄油嘴",
    "划线",
    "气门嘴",
    "轮胎",
    "轮辋材质",
    "轮辐材质",
    "螺孔数及PCD",
    "螺孔直径",
    "定位方式",
    "中心孔",
    "风孔",
    "铆钉",
    "轴管位置",
    "气门孔",
]

# 中文展示名（与 CHECKLIST_KEYS 一一对应，用于打印/表格）
CHECKLIST_LABELS: Dict[str, str] = {
    "材质": "材质",
    "颜色": "颜色",
    "偏距": "偏距",
    "轴管尺寸_外径_内径_长度_mm": "轴管尺寸（外径×内径×长度）",
    "左_右轴承档": "左/右轴承档",
    "轴承": "轴承",
    "油封": "油封",
    "防尘盖": "防尘盖",
    "键槽": "键槽",
    "黄油嘴": "黄油嘴",
    "划线": "划线",
    "气门嘴": "气门嘴",
    "轮胎": "轮胎",
    "轮辋材质": "轮辋材质",
    "轮辐材质": "轮辐材质",
    "螺孔数及PCD": "螺孔数及 PCD",
    "螺孔直径": "螺孔直径",
    "定位方式": "定位方式",
    "中心孔": "中心孔",
    "风孔": "风孔",
    "铆钉": "铆钉",
    "轴管位置": "轴管位置",
    "气门孔": "气门孔",
}


def empty_checklist() -> Dict[str, str]:
    """空模板，值为空字符串表示待填写。"""
    return {k: "" for k in CHECKLIST_KEYS}


def format_confirmation_markdown(values: Dict[str, str]) -> str:
    """生成 Markdown 确认表（图中值 / 未标注 / 待确认）。"""
    lines = ["| 参数 | 确认值或状态 |", "|------|--------------|"]
    for k in CHECKLIST_KEYS:
        label = CHECKLIST_LABELS.get(k, k)
        v = (values.get(k) or "").strip() or "待确认"
        lines.append(f"| {label} | {v} |")
    return "\n".join(lines)


def save_checklist_json(values: Dict[str, str], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(values, f, ensure_ascii=False, indent=2)
