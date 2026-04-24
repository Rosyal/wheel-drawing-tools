# -*- coding: utf-8 -*-
"""
钢轮「总图」版面：尽量接近企业 DWG 单页结构（网格区、BOM、标题栏、剖切符号、尺寸样式）。
说明：仍为程序矢量绘制，不等同于 AutoCAD 模板 + 真实断面曲线与 GD&T；要完全一致请提供标准 DWG 母版。
"""
import os
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import drawing_engine as de
import wheel_drawing as wd
import cad_dxf as cad


DEFAULT_TECH = """技术要求（示例，可在 JSON「技术要求」中整段替换）：
1. 焊接质量应符合 GB/T 6417.1、GB/T 12470 等相关标准，焊缝无裂纹、未熔合等缺陷。
2. 涂装与防锈：涂层厚度、附着力及耐盐雾性能按企业规范执行。
3. 动平衡：不平衡量及跳动按图纸或企业试验规范控制。
4. 外观：无毛刺、碰伤；标识清晰。
5. 其它：未注尺寸公差按企业一般公差规定。"""


def _merged_draw_params(params: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(params)
    out.update(wd.params_to_float_dict(params))
    return out


def _f(params: Dict[str, Any], key: str, default: float) -> float:
    v = params.get(key, default)
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(default)


def _draw_zone_grid(
    ax,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    cols: int = 8,
    rows: int = 6,
) -> None:
    """沿图框内侧绘制分区网格线，下标 1…cols，左标 A…（自下而上）。"""
    lw_fine = 0.35
    lw_main = 0.55
    # 外圈粗线
    ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], color="black", linewidth=1.0, clip_on=False)
    # 竖向分区
    for i in range(1, cols):
        t = i / cols
        x = x0 + t * (x1 - x0)
        ax.plot([x, x], [y0, y1], color="0.35", linewidth=lw_fine, clip_on=False)
    # 横向分区
    for j in range(1, rows):
        t = j / rows
        y = y0 + t * (y1 - y0)
        ax.plot([x0, x1], [y, y], color="0.35", linewidth=lw_fine, clip_on=False)
    # 下侧数字 1…8
    for i in range(cols):
        xc = x0 + (i + 0.5) / cols * (x1 - x0)
        ax.text(xc, y0 - 0.012, str(i + 1), ha="center", va="top", fontsize=7, clip_on=False)
    # 左侧字母 A 在下 … F 在上
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:rows]
    for j in range(rows):
        yc = y0 + (j + 0.5) / rows * (y1 - y0)
        ax.text(x0 - 0.012, yc, letters[rows - 1 - j], ha="right", va="center", fontsize=7, clip_on=False)


def _dim_horizontal(ax, x0: float, x1: float, y: float, text: str, tick: float = 2.0) -> None:
    """简单水平尺寸线（工程图风格示意）。"""
    ax.plot([x0, x1], [y, y], "k-", linewidth=0.6)
    ax.plot([x0, x0], [y - tick, y + tick], "k-", linewidth=0.6)
    ax.plot([x1, x1], [y - tick, y + tick], "k-", linewidth=0.6)
    ax.text((x0 + x1) / 2, y + tick * 1.2, text, ha="center", va="bottom", fontsize=6)


def _draw_section_cc(ax, params: Dict[str, Any]) -> None:
    et = _f(params, "偏距ET", 16)
    rim_w = _f(params, "轮辋宽度_mm", 101.6)
    rim_t = _f(params, "轮辋厚度_mm", 2.5)
    disc_t = _f(params, "轮辐厚度_mm", 4.0)
    rim_tol = str(params.get("轮辋宽度公差", "±1.5")).strip()
    et_tol = str(params.get("偏距公差", "±1")).strip()
    ax.set_aspect("equal")
    ax.axis("off")
    ax.plot([0, 0], [-55, 55], color="black", linewidth=1.0)
    ax.add_patch(
        Rectangle((-et, -disc_t / 2), et, disc_t, fill=False, edgecolor="black", linewidth=1.2)
    )
    y0 = -rim_t / 2
    ax.plot([0, rim_w], [y0, y0], "k-", linewidth=1.0)
    ax.plot([0, rim_w], [rim_t / 2, rim_t / 2], "k-", linewidth=1.0)
    ax.plot([rim_w, rim_w], [y0, rim_t / 2], "k-", linewidth=1.0)
    ax.plot([0, 0], [y0, rim_t / 2], "k-", linewidth=1.0)
    _dim_horizontal(ax, 0, rim_w, rim_t / 2 + 18, f"{rim_w:.1f}{rim_tol}")
    _dim_horizontal(ax, -et, 0, -rim_t / 2 - 18, f"ET{et:.0f}{et_tol}")
    ax.text(-et / 2, disc_t / 2 + 8, f"轮辐厚 {disc_t:g}", ha="center", fontsize=6)
    ax.text(rim_w / 2, y0 - 12, f"轮辋厚 {rim_t:g}", ha="center", fontsize=6)
    ax.set_title("C-C", fontsize=10, weight="bold", pad=6, fontfamily="sans-serif")
    ax.set_xlim(-et - 20, rim_w + 25)
    ax.set_ylim(-52, 58)


def _draw_cutting_plane_cc(ax_front, d_outer: float) -> None:
    """正视图：过中心的剖切位置线 + C 标记（示意）。"""
    cx = d_outer / 2
    y0, y1 = ax_front.get_ylim()
    ax_front.plot([cx, cx], [y0, y1], linestyle=(0, (4, 3)), color="black", linewidth=0.9, zorder=5)
    ax_front.text(cx + d_outer * 0.02, y1 - d_outer * 0.02, "C", fontsize=9, fontweight="bold", zorder=6)
    ax_front.text(cx + d_outer * 0.02, y0 + d_outer * 0.02, "C", fontsize=9, fontweight="bold", zorder=6)
    ax_front.text(cx + d_outer * 0.06, (y0 + y1) / 2, "C-C", fontsize=8, rotation=90, va="center", zorder=6)


def _build_bom_rows(params: Dict[str, Any]) -> List[List[str]]:
    raw = params.get("明细表")
    if isinstance(raw, list) and len(raw) > 0:
        rows: List[List[str]] = []
        for i, row in enumerate(raw, 1):
            if isinstance(row, dict):
                rows.append([
                    str(row.get("序号", i)),
                    str(row.get("代号", "")),
                    str(row.get("名称", "")),
                    str(row.get("材料", "")),
                    str(row.get("数量", "")),
                    str(row.get("单重", "")),
                ])
            else:
                rows.append([str(i)] + [str(x) for x in row])
        return rows
    rim = str(params.get("轮辋件号", "")) or "—"
    spk = str(params.get("轮辐件号", "")) or "—"
    mat_r = str(params.get("轮辋材质", "")) or "—"
    mat_s = str(params.get("轮辐材质", "")) or "—"
    wr = str(params.get("轮辋重_kg", "")) or "—"
    ws = str(params.get("轮辐重_kg", "")) or "—"
    return [
        ["1", spk, "轮辐", mat_s, "1", ws],
        ["2", rim, "轮辋", mat_r, "1", wr],
    ]


def _draw_bom(fig, rect: Tuple[float, float, float, float], params: Dict[str, Any]) -> None:
    """在 rect=(l,b,w,h) 图坐标系中绘制明细表。"""
    left, bottom, w, h = rect
    ax_tbl = fig.add_axes([left, bottom, w, h])
    ax_tbl.axis("off")
    headers = ["序号", "代号", "名称", "材料", "数量", "单重(kg)"]
    rows = _build_bom_rows(params)
    data = [headers] + rows
    colw = [0.06, 0.26, 0.14, 0.18, 0.08, 0.12]
    tab = ax_tbl.table(
        cellText=data,
        cellLoc="center",
        loc="upper center",
        colWidths=colw,
    )
    tab.auto_set_font_size(False)
    tab.set_fontsize(7)
    tab.scale(1, 1.35)
    for (i, j), cell in tab.get_celld().items():
        cell.set_edgecolor("black")
        cell.set_linewidth(0.6)
        if i == 0:
            cell.set_facecolor("#E8E8E8")
            cell.get_text().set_weight("bold")


def _draw_title_block(ax, params: Dict[str, Any], rect: Tuple[float, float, float, float]) -> None:
    """右下角标题栏分区（示意）。"""
    left, bottom, w, h = rect
    ax.plot(
        [left, left + w, left + w, left, left],
        [bottom, bottom, bottom + h, bottom + h, bottom],
        color="black",
        linewidth=0.9,
        clip_on=False,
    )
    # 内分栏
    xsplit = left + w * 0.55
    ax.plot([xsplit, xsplit], [bottom, bottom + h], color="black", linewidth=0.5, clip_on=False)
    name = str(params.get("产品名称", "钢制车轮"))
    dno = str(params.get("图号", params.get("型号", "")))
    spec = str(params.get("规格型号", ""))
    comp = str(params.get("单位名称", "浙江铸轮实业有限公司"))
    mass = str(params.get("重量_kg", params.get("总重_kg", "")))
    ax.text(left + 0.01, bottom + h - 0.02, f"名称  {name}", fontsize=7, va="top", clip_on=False)
    ax.text(left + 0.01, bottom + h - 0.055, f"规格  {spec}", fontsize=7, va="top", clip_on=False)
    ax.text(left + 0.01, bottom + h - 0.09, f"图号  {dno}", fontsize=7, va="top", weight="bold", clip_on=False)
    ax.text(left + 0.01, bottom + 0.02, comp[:18], fontsize=6, va="bottom", clip_on=False)
    ax.text(xsplit + 0.01, bottom + h - 0.03, f"比例  1:1\n重量  {mass or '—'}\n共张  1", fontsize=7, va="top", clip_on=False)
    ax.text(xsplit + 0.01, bottom + 0.015, "设计    校对    审核    日期", fontsize=6, va="bottom", clip_on=False)


def draw_formal_wheel_sheet_png(params: Dict[str, Any], output_path: str, dpi: int = 200) -> str:
    """生成接近企业总图版式的单页 PNG（高分辨率便于审阅）。"""
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    fig = plt.figure(figsize=(16.54, 11.69))
    fig.patch.set_facecolor("white")

    ax_frame = fig.add_axes([0, 0, 1, 1])
    ax_frame.set_xlim(0, 1)
    ax_frame.set_ylim(0, 1)
    ax_frame.axis("off")

    # 双外框
    ax_frame.add_patch(Rectangle((0.015, 0.015), 0.97, 0.97, fill=False, edgecolor="black", linewidth=1.4))
    ax_frame.add_patch(Rectangle((0.028, 0.028), 0.944, 0.944, fill=False, edgecolor="black", linewidth=0.6))

    # 主绘图区（网格分区）
    gx0, gy0, gx1, gy1 = 0.055, 0.24, 0.945, 0.88
    _draw_zone_grid(ax_frame, gx0, gy0, gx1, gy1, cols=8, rows=6)

    product = str(params.get("产品名称", "钢制车轮"))
    drawing_no = str(params.get("图号", params.get("型号", "")))
    company = str(params.get("单位名称", "浙江铸轮实业有限公司"))
    spec = str(params.get("规格型号", params.get("规格", "")))

    ax_frame.text(0.5, 0.965, product + ("    " + spec if spec else ""), ha="center", va="top", fontsize=13, weight="bold")
    ax_frame.text(0.5, 0.935, f"图号  {drawing_no}          {company}", ha="center", va="top", fontsize=9)

    # 左：剖视
    ax_sec = fig.add_axes([0.075, 0.30, 0.20, 0.44])
    _draw_section_cc(ax_sec, params)

    # 中：正视图
    ax_front = fig.add_axes([0.30, 0.30, 0.32, 0.46])
    shapes = wd.build_wheel_front_shape_definition(params)
    merged = _merged_draw_params(params)
    de.render_shapes_on_ax(ax_front, shapes, merged, scale=1.0, set_aspect_equal=True, autoscale=True)
    d_outer = float(de._params_for_eval(merged).get("轮幅外径", 300))
    _draw_cutting_plane_cc(ax_front, d_outer)
    ax_front.set_title("正视图", fontsize=10, weight="bold", pad=8)
    ax_front.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)
    for spine in ax_front.spines.values():
        spine.set_linewidth(0.8)

    # 右：技术要求
    ax_note = fig.add_axes([0.645, 0.30, 0.30, 0.46])
    ax_note.axis("off")
    tech = str(params.get("技术要求", "") or "").strip() or DEFAULT_TECH
    ax_note.add_patch(Rectangle((0, 0), 1, 1, transform=ax_note.transAxes, fill=False, edgecolor="black", linewidth=0.8))
    ax_note.text(0.04, 0.96, "技术要求", fontsize=10, weight="bold", va="top", transform=ax_note.transAxes)
    ax_note.text(0.04, 0.88, tech, fontsize=6.8, va="top", ha="left", linespacing=1.45, transform=ax_note.transAxes)

    # 明细表（BOM）
    _draw_bom(fig, (0.055, 0.115, 0.62, 0.10), params)

    # 右下角标题栏
    _draw_title_block(ax_frame, params, (0.685, 0.028, 0.26, 0.095))

    out = os.path.abspath(output_path)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    fig.savefig(out, dpi=dpi, facecolor="white", edgecolor="none")
    plt.close(fig)
    return out


def build_formal_sheet_dxf_shapes(params: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], Dict[str, float]]:
    merged = _merged_draw_params(params)
    num_params = de._params_for_eval(merged)

    shapes_w = wd.build_wheel_front_shape_definition(params)
    d_outer = float(num_params.get("轮幅外径", 300))
    scale = min(110.0 / max(d_outer, 1.0), 1.0)
    cx, cy = 210.0, 175.0
    dx = cx - d_outer / 2 * scale
    dy = cy - d_outer / 2 * scale
    front_flat = de.flatten_shapes(shapes_w, merged, scale=scale, dx=dx, dy=dy)

    lines: List[Dict[str, Any]] = [
        {"type": "rect", "x": 5, "y": 5, "width": 410, "height": 287, "fill": False, "edgecolor": "black"},
    ]
    et = _f(params, "偏距ET", 16)
    rim_w = _f(params, "轮辋宽度_mm", 101.6)
    rim_t = _f(params, "轮辋厚度_mm", 2.5)
    disc_t = _f(params, "轮辐厚度_mm", 4.0)
    sx0, sy0 = 25.0, 120.0
    sec_lines = [
        {"type": "line", "x1": sx0, "y1": sy0 - 50, "x2": sx0, "y2": sy0 + 50, "color": "black", "linewidth": 1.0},
        {"type": "rect", "x": sx0 - et, "y": sy0 - disc_t / 2, "width": et, "height": disc_t, "fill": False, "edgecolor": "black"},
        {"type": "line", "x1": sx0, "y1": sy0 - rim_t / 2, "x2": sx0 + rim_w, "y2": sy0 - rim_t / 2, "color": "black", "linewidth": 1.0},
        {"type": "line", "x1": sx0, "y1": sy0 + rim_t / 2, "x2": sx0 + rim_w, "y2": sy0 + rim_t / 2, "color": "black", "linewidth": 1.0},
        {"type": "line", "x1": sx0 + rim_w, "y1": sy0 - rim_t / 2, "x2": sx0 + rim_w, "y2": sy0 + rim_t / 2, "color": "black", "linewidth": 1.0},
    ]
    for s in sec_lines:
        lines.append(s)

    product = str(params.get("产品名称", "钢制车轮"))
    drawing_no = str(params.get("图号", params.get("型号", "")))
    company = str(params.get("单位名称", "浙江铸轮实业有限公司"))
    title_lines = [
        {"type": "text", "x": 210, "y": 275, "text": f"{product}  {params.get('规格型号', '')}", "fontsize": 3.5},
        {"type": "text", "x": 210, "y": 268, "text": f"图号 {drawing_no}  {company}", "fontsize": 2.8},
        {"type": "text", "x": 30, "y": 22, "text": "C-C", "fontsize": 2.8},
        {"type": "text", "x": 210, "y": 22, "text": "正视图", "fontsize": 2.8},
    ]

    combined = lines + front_flat + title_lines
    return combined, {}


def export_formal_wheel_sheet(
    params: Dict[str, Any],
    out_dir: str,
    base_name: str,
    png: bool = True,
    dxf: bool = True,
    dwg: bool = False,
) -> Tuple[str, str, str]:
    os.makedirs(out_dir, exist_ok=True)
    png_path = ""
    dxf_path = ""
    dwg_path = ""
    if png:
        png_path = os.path.join(out_dir, base_name + "_formal.png")
        draw_formal_wheel_sheet_png(params, png_path)
    if dxf:
        shapes, fp = build_formal_sheet_dxf_shapes(params)
        dxf_path = os.path.join(out_dir, base_name + "_formal.dxf")
        cad.write_dxf(shapes, fp, dxf_path)
    if dwg:
        try:
            shapes, fp = build_formal_sheet_dxf_shapes(params)
            dwg_path = os.path.join(out_dir, base_name + "_formal.dwg")
            cad.write_dwg(shapes, fp, dwg_path)
        except RuntimeError as e:
            dwg_path = ""
            print("DWG 未生成:", e)
    return png_path, dxf_path, dwg_path
