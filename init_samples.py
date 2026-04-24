# -*- coding: utf-8 -*-
"""
初始化示例图纸模板，便于首次运行即可体验
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import database as db


def add_sample_templates():
    db.init_db()
    templates = db.list_templates()
    if any(t["name"] == "矩形板" for t in templates):
        print("示例模板已存在，跳过")
        return

    # 示例1：矩形板（参数 L=长, W=宽）
    db.add_template(
        name="矩形板",
        description="简单矩形板，参数为长度 L 和宽度 W（毫米）",
        shape_definition=[
            {"type": "rect", "x": 0, "y": 0, "width": "L", "height": "W", "facecolor": "#E8E8E8", "edgecolor": "black"},
            {"type": "text", "x": "L/2", "y": "W+5", "text": "L={L}  W={W}", "fontsize": 10},
        ],
        parameters=[
            {"param_name": "L", "default_value": 100, "unit": "mm", "min_value": 10, "max_value": 1000},
            {"param_name": "W", "default_value": 60, "unit": "mm", "min_value": 10, "max_value": 500},
        ],
    )

    # 示例2：圆盘（直径 D）
    db.add_template(
        name="圆盘",
        description="圆形板，参数为直径 D（毫米）",
        shape_definition=[
            {"type": "circle", "cx": "D/2", "cy": "D/2", "r": "D/2", "facecolor": "#E0F0E0", "edgecolor": "black"},
            {"type": "text", "x": "D/2", "y": "D+8", "text": "D={D}", "fontsize": 10},
        ],
        parameters=[
            {"param_name": "D", "default_value": 80, "unit": "mm", "min_value": 10, "max_value": 500},
        ],
    )

    # 示例3：带圆角的矩形（L, W, R=圆角半径）
    db.add_template(
        name="圆角矩形",
        description="矩形板带圆角，参数 L=长, W=宽, R=圆角半径",
        shape_definition=[
            {"type": "rect", "x": 0, "y": 0, "width": "L", "height": "W", "facecolor": "#F0E8FF", "edgecolor": "black"},
            {"type": "circle", "cx": "R", "cy": "R", "r": "R", "facecolor": "#F0E8FF", "edgecolor": "black"},
            {"type": "circle", "cx": "L-R", "cy": "R", "r": "R", "facecolor": "#F0E8FF", "edgecolor": "black"},
            {"type": "circle", "cx": "R", "cy": "W-R", "r": "R", "facecolor": "#F0E8FF", "edgecolor": "black"},
            {"type": "circle", "cx": "L-R", "cy": "W-R", "r": "R", "facecolor": "#F0E8FF", "edgecolor": "black"},
            {"type": "text", "x": "L/2", "y": "W+6", "text": "L={L}  W={W}  R={R}", "fontsize": 9},
        ],
        parameters=[
            {"param_name": "L", "default_value": 120, "unit": "mm", "min_value": 20, "max_value": 800},
            {"param_name": "W", "default_value": 70, "unit": "mm", "min_value": 20, "max_value": 400},
            {"param_name": "R", "default_value": 10, "unit": "mm", "min_value": 0, "max_value": 50},
        ],
    )

    print("已添加示例模板：矩形板、圆盘、圆角矩形")


if __name__ == "__main__":
    add_sample_templates()
