# -*- coding: utf-8 -*-
"""
钢轮轮幅正视图：根据几何参数动态生成 shape_definition 并导出 PNG/DXF。
螺栓孔数量可变（4～12），角度均布。
"""
import os
from typing import Dict, Any, List, Tuple

from wheel_params_checklist import CHECKLIST_KEYS


def build_wheel_front_shape_definition(params: Dict[str, Any]) -> List[Dict]:
    """
    构建轮幅正视图几何定义。
    必填数值参数：轮幅外径, PCD, 中心孔直径, 轮毂内孔, 螺栓孔直径
    螺栓数量：整数，默认 6
    型号：字符串，用于图内文字（可选）
    """
    for k in ("轮幅外径", "PCD", "中心孔直径", "轮毂内孔", "螺栓孔直径"):
        float(params[k])
    n = int(params.get("螺栓数量", 6))
    if n < 3 or n > 16:
        raise ValueError("螺栓数量应在 3～16 之间")
    c = "轮幅外径/2"
    shapes: List[Dict] = [
        {"type": "circle", "cx": c, "cy": c, "r": "轮幅外径/2", "facecolor": "#E8E8E8", "edgecolor": "black"},
        {"type": "circle", "cx": c, "cy": c, "r": "中心孔直径/2", "facecolor": "white", "edgecolor": "black"},
        {"type": "circle", "cx": c, "cy": c, "r": "轮毂内孔/2", "facecolor": "#F0F0F0", "edgecolor": "black"},
    ]
    step = 360.0 / n
    for k in range(n):
        deg = k * step
        rad = f"{deg}*pi/180"
        shapes.append({
            "type": "circle",
            "cx": f"{c}+PCD/2*cos({rad})",
            "cy": f"{c}+PCD/2*sin({rad})",
            "r": "螺栓孔直径/2",
            "facecolor": "white",
            "edgecolor": "black",
        })
    # 可选：风孔（均布在「中心孔半径与 PCD 半径」的中径圆上）
    nv = int(params.get("风孔数量", 0) or 0)
    if nv > 0 and nv <= 24:
        rv_d = str(params.get("风孔圆半径", "")).strip()
        if not rv_d:
            rv_d = "(中心孔直径/2+PCD/2)/2"
        vh = float(params.get("风孔直径", 8))
        vstep = 360.0 / nv
        for k in range(nv):
            deg = k * vstep
            rad = f"{deg}*pi/180"
            shapes.append({
                "type": "circle",
                "cx": f"{c}+{rv_d}*cos({rad})",
                "cy": f"{c}+{rv_d}*sin({rad})",
                "r": str(vh / 2),
                "facecolor": "#D0E8FF",
                "edgecolor": "blue",
            })
    # 可选：气门孔（单孔，角度默认 90°）
    vdia = params.get("气门孔直径")
    if vdia is not None and str(vdia).strip() != "":
        vdia_f = float(vdia)
        vang = float(params.get("气门孔角度", 90))
        radv = f"{vang}*pi/180"
        r_pos = str(params.get("气门孔圆半径", "")).strip()
        if not r_pos:
            r_pos = "(轮幅外径/2+PCD/2)/2"
        shapes.append({
            "type": "circle",
            "cx": f"{c}+{r_pos}*cos({radv})",
            "cy": f"{c}+{r_pos}*sin({radv})",
            "r": str(vdia_f / 2),
            "facecolor": "#FFE0E0",
            "edgecolor": "red",
        })

    model = str(params.get("型号", "钢轮")).strip() or "钢轮"
    bolt_spec = str(params.get("螺栓规格", "M14")).strip() or "M14"
    et = str(params.get("偏距ET", "")).strip()
    extra = f" ET{et}" if et else ""
    shapes.append({
        "type": "text",
        "x": c,
        "y": "轮幅外径/2+15",
        "text": f"{model}  φ{{轮幅外径}} {n}×PCD{{PCD}} φ{{螺栓孔直径}}{extra}",
        "fontsize": 8,
    })
    return shapes


def params_to_float_dict(params: Dict[str, Any]) -> Dict[str, float]:
    """绘图引擎需要的浮点参数字典（含表达式中的参数名）。"""
    keys = ["轮幅外径", "PCD", "中心孔直径", "轮毂内孔", "螺栓孔直径", "圆角默认", "倒角默认"]
    out = {}
    for k in keys:
        if k in params and params[k] is not None and str(params[k]).strip() != "":
            out[k] = float(params[k])
    return out


def export_wheel(
    params: Dict[str, Any],
    out_dir: str,
    base_name: str,
    png: bool = True,
    dxf: bool = True,
    dwg: bool = False,
) -> Tuple[str, str, str]:
    """
    导出轮幅正视图。params 须含几何键；返回 (png_path, dxf_path, dwg_path)，未生成则为 ''。
    dwg=True 时需安装 ODA File Converter。
    """
    import drawing_engine as de
    import cad_dxf as cad

    os.makedirs(out_dir, exist_ok=True)
    shapes = build_wheel_front_shape_definition(params)
    fd = params_to_float_dict(params)
    png_path = ""
    dxf_path = ""
    dwg_path = ""
    if png:
        png_path = os.path.join(out_dir, base_name + ".png")
        de.draw_to_file(shapes, fd, png_path, title=params.get("型号", "钢轮"))
    if dxf:
        dxf_path = os.path.join(out_dir, base_name + ".dxf")
        cad.write_dxf(shapes, fd, dxf_path)
    if dwg:
        dwg_path = os.path.join(out_dir, base_name + ".dwg")
        try:
            cad.write_dwg(shapes, fd, dwg_path)
        except RuntimeError as e:
            dwg_path = ""
            print("DWG 未生成:", e)
    return png_path, dxf_path, dwg_path


def merge_checklist_to_params(geometry: Dict[str, Any], checklist: Dict[str, str]) -> Dict[str, Any]:
    """合并几何参数与 23 项清单（清单中非空项写入同名字段，供保存 JSON）。"""
    out = dict(geometry)
    for k in CHECKLIST_KEYS:
        v = checklist.get(k, "")
        if v is not None and str(v).strip():
            out[k] = str(v).strip()
    return out
