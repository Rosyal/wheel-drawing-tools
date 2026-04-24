# -*- coding: utf-8 -*-
"""
添加轮幅正视图模板（轮毂行业），并生成 CL08JA15 图纸（PNG + DXF）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import database as db
import drawing_engine as de
import cad_dxf as cad
from datetime import datetime

# 轮幅正视图：外圆、中心孔、轮毂内孔、6 个螺栓孔（圆心在 PCD 圆上，均布）
# 圆心取 (轮幅外径/2, 轮幅外径/2) 使图形在正象限
def make_wheel_front_shapes():
    c = "轮幅外径/2"
    shapes = [
        # 外轮廓
        {"type": "circle", "cx": c, "cy": c, "r": "轮幅外径/2", "facecolor": "#E8E8E8", "edgecolor": "black"},
        # 中心孔
        {"type": "circle", "cx": c, "cy": c, "r": "中心孔直径/2", "facecolor": "white", "edgecolor": "black"},
        # 轮毂内孔
        {"type": "circle", "cx": c, "cy": c, "r": "轮毂内孔/2", "facecolor": "#F0F0F0", "edgecolor": "black"},
    ]
    # 6 孔均布：0°, 60°, 120°, 180°, 240°, 300°
    for i, deg in enumerate([0, 60, 120, 180, 240, 300]):
        rad = f"{deg}*pi/180"
        shapes.append({
            "type": "circle",
            "cx": f"{c}+PCD/2*cos({rad})",
            "cy": f"{c}+PCD/2*sin({rad})",
            "r": "螺栓孔直径/2",
            "facecolor": "white",
            "edgecolor": "black",
        })
    # 标注文字（放在外圆上方）
    shapes.append({
        "type": "text",
        "x": c,
        "y": "轮幅外径/2+15",
        "text": "CL08JA15  φ{轮幅外径} PCD{PCD} 6×M12",
        "fontsize": 9,
    })
    return shapes


def main():
    db.init_db()
    shapes = make_wheel_front_shapes()
    params_list = [
        {"param_name": "轮幅外径", "default_value": 286, "unit": "mm", "min_value": 200, "max_value": 500},
        {"param_name": "PCD", "default_value": 165, "unit": "mm", "min_value": 100, "max_value": 300},
        {"param_name": "中心孔直径", "default_value": 115, "unit": "mm", "min_value": 50, "max_value": 200},
        {"param_name": "轮毂内孔", "default_value": 61, "unit": "mm", "min_value": 30, "max_value": 120},
        {"param_name": "螺栓孔直径", "default_value": 9.5, "unit": "mm", "min_value": 8, "max_value": 20},
        {"param_name": "圆角默认", "default_value": 3, "unit": "mm"},
        {"param_name": "倒角默认", "default_value": 2, "unit": "mm"},
    ]
    name = "轮幅正视图_CL08JA"
    desc = "轮毂轮幅正视图（6孔均布）。含外径、PCD、中心孔、轮毂内孔、螺栓孔；圆角R、倒角C供标注用。"
    try:
        tid = db.add_template(name, desc, shapes, params_list)
        print("已添加模板:", name, "id=", tid)
    except Exception as e:
        if "UNIQUE" in str(e) or "unique" in str(e).lower():
            print("模板已存在，跳过添加。")
        else:
            raise
    # CL08JA15 参数（您要求的）
    cl08ja15 = {
        "轮幅外径": 286,
        "PCD": 165,
        "中心孔直径": 115,
        "轮毂内孔": 61,
        "螺栓孔直径": 9.5,
        "圆角默认": 3,
        "倒角默认": 2,
    }
    tpl = next((t for t in db.list_templates() if t["name"] == name), None)
    if not tpl:
        print("未找到模板，请先添加。")
        return
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(out_dir, exist_ok=True)
    base = f"CL08JA15_轮幅正视图_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    png_path = os.path.join(out_dir, base + ".png")
    dxf_path = os.path.join(out_dir, base + ".dxf")
    de.draw_to_file(tpl["shape_definition"], cl08ja15, png_path, title="CL08JA15 轮幅正视图")
    cad.write_dxf(tpl["shape_definition"], cl08ja15, dxf_path)
    db.add_record(tpl["id"], cl08ja15, png_path)
    print("已生成 CL08JA15 图纸:")
    print("  PNG:", os.path.abspath(png_path))
    print("  DXF:", os.path.abspath(dxf_path))


if __name__ == "__main__":
    main()
