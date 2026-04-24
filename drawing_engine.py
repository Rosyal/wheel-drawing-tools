# -*- coding: utf-8 -*-
"""
参数化绘图引擎：根据模板定义和参数值生成图纸图像
支持的图形类型：rect（矩形）, circle（圆）, line（线段）, arc（圆弧）, text（文字）
表达式支持：参数名、+ - * /、sqrt/cos/sin/pi（如 PCD/2*cos(60*pi/180)）
"""
import re
import os
import math
from typing import Dict, List, Any

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Arc
    from matplotlib.lines import Line2D
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


def _eval_expr(expr: Any, params: Dict[str, float]) -> float:
    """将表达式求值，支持参数名、四则运算及 sqrt/cos/sin/pi"""
    if isinstance(expr, (int, float)):
        return float(expr)
    s = str(expr).strip()
    for name, val in params.items():
        s = re.sub(rf"\b{re.escape(name)}\b", str(val), s)
    safe = {"sqrt": math.sqrt, "cos": math.cos, "sin": math.sin, "pi": math.pi}
    try:
        return float(eval(s, {"__builtins__": {}}, safe))
    except Exception:
        return 0.0


def _get_num(attrs: Dict, key: str, params: Dict[str, float], default: float = 0) -> float:
    return _eval_expr(attrs.get(key, default), params)


def _params_for_eval(params: Dict[str, Any]) -> Dict[str, float]:
    """将混合类型参数字典转为可参与表达式求值的浮点字典。"""
    out: Dict[str, float] = {}
    for k, v in params.items():
        if isinstance(v, bool):
            continue
        if isinstance(v, (int, float)):
            out[k] = float(v)
        elif isinstance(v, str) and v.strip():
            try:
                out[k] = float(v)
            except ValueError:
                pass
    return out


def render_shapes_on_ax(
    ax,
    shape_definition: List[Dict],
    params: Dict[str, Any],
    scale: float = 1.0,
    set_aspect_equal: bool = True,
    autoscale: bool = True,
):
    """在指定 Axes 上绘制参数化图形（用于多视口工程图）；params 可含型号等字符串键。"""
    if not HAS_MATPLOTLIB:
        raise RuntimeError("请安装 matplotlib: pip install matplotlib")
    for sh in shape_definition:
        kind = (sh.get("type") or "line").lower()
        if kind == "rect":
            x = _get_num(sh, "x", params) * scale
            y = _get_num(sh, "y", params) * scale
            w = _get_num(sh, "width", params) * scale
            h = _get_num(sh, "height", params) * scale
            fill = sh.get("fill", True)
            fc = sh.get("facecolor", "lightgray")
            ec = sh.get("edgecolor", "black")
            rect = Rectangle((x, y), w, h, facecolor=fc if fill else "none", edgecolor=ec, linewidth=1.5)
            ax.add_patch(rect)
        elif kind == "circle":
            cx = _get_num(sh, "cx", params) * scale
            cy = _get_num(sh, "cy", params) * scale
            r = _get_num(sh, "r", params) * scale
            fill = sh.get("fill", True)
            fc = sh.get("facecolor", "lightgray")
            ec = sh.get("edgecolor", "black")
            circle = Circle((cx, cy), r, facecolor=fc if fill else "none", edgecolor=ec, linewidth=1.5)
            ax.add_patch(circle)
        elif kind == "arc":
            cx = _get_num(sh, "cx", params) * scale
            cy = _get_num(sh, "cy", params) * scale
            r = _get_num(sh, "r", params) * scale
            start_angle = _get_num(sh, "start_angle", params)
            end_angle = _get_num(sh, "end_angle", params)
            ec = sh.get("edgecolor", "black")
            arc = Arc((cx, cy), 2 * r, 2 * r, angle=0, theta1=start_angle, theta2=end_angle, edgecolor=ec, linewidth=1.5)
            ax.add_patch(arc)
        elif kind == "line":
            x1 = _get_num(sh, "x1", params) * scale
            y1 = _get_num(sh, "y1", params) * scale
            x2 = _get_num(sh, "x2", params) * scale
            y2 = _get_num(sh, "y2", params) * scale
            color = sh.get("color", "black")
            lw = _eval_expr(sh.get("linewidth", 1.5), params)
            ax.add_line(Line2D([x1, x2], [y1, y2], color=color, linewidth=lw))
        elif kind == "text":
            tx = _get_num(sh, "x", params) * scale
            ty = _get_num(sh, "y", params) * scale
            text = str(sh.get("text", ""))
            for pname, pval in params.items():
                text = text.replace("{" + pname + "}", str(pval))
            fontsize = int(_eval_expr(sh.get("fontsize", 10), params))
            ax.text(tx, ty, text, fontsize=fontsize, verticalalignment="bottom")
    if set_aspect_equal:
        ax.set_aspect("equal")
    if autoscale:
        ax.autoscale()


def render_shapes(shape_definition: List[Dict], params: Dict[str, float], scale: float = 1.0):
    """
    在 matplotlib 当前 figure 的当前 axes 上绘制图形
    :param shape_definition: 图形列表
    :param params: 参数名 -> 数值
    :param scale: 整体缩放
    """
    if not HAS_MATPLOTLIB:
        raise RuntimeError("请安装 matplotlib: pip install matplotlib")
    ax = plt.gca()
    render_shapes_on_ax(ax, shape_definition, params, scale=scale, set_aspect_equal=True, autoscale=True)


def flatten_shapes(
    shape_definition: List[Dict],
    params: Dict[str, Any],
    scale: float = 1.0,
    dx: float = 0.0,
    dy: float = 0.0,
) -> List[Dict[str, Any]]:
    """将含表达式的图形求值为常量坐标，便于平移、缩放后合并导出 DXF。"""
    fp = _params_for_eval(params)
    out: List[Dict[str, Any]] = []
    for sh in shape_definition:
        kind = (sh.get("type") or "line").lower()
        if kind == "rect":
            out.append({
                "type": "rect",
                "x": _get_num(sh, "x", fp) * scale + dx,
                "y": _get_num(sh, "y", fp) * scale + dy,
                "width": _get_num(sh, "width", fp) * scale,
                "height": _get_num(sh, "height", fp) * scale,
                "fill": sh.get("fill", True),
                "facecolor": sh.get("facecolor", "lightgray"),
                "edgecolor": sh.get("edgecolor", "black"),
            })
        elif kind == "circle":
            out.append({
                "type": "circle",
                "cx": _get_num(sh, "cx", fp) * scale + dx,
                "cy": _get_num(sh, "cy", fp) * scale + dy,
                "r": _get_num(sh, "r", fp) * scale,
                "fill": sh.get("fill", True),
                "facecolor": sh.get("facecolor", "lightgray"),
                "edgecolor": sh.get("edgecolor", "black"),
            })
        elif kind == "arc":
            out.append({
                "type": "arc",
                "cx": _get_num(sh, "cx", fp) * scale + dx,
                "cy": _get_num(sh, "cy", fp) * scale + dy,
                "r": _get_num(sh, "r", fp) * scale,
                "start_angle": _get_num(sh, "start_angle", fp),
                "end_angle": _get_num(sh, "end_angle", fp),
                "edgecolor": sh.get("edgecolor", "black"),
            })
        elif kind == "line":
            out.append({
                "type": "line",
                "x1": _get_num(sh, "x1", fp) * scale + dx,
                "y1": _get_num(sh, "y1", fp) * scale + dy,
                "x2": _get_num(sh, "x2", fp) * scale + dx,
                "y2": _get_num(sh, "y2", fp) * scale + dy,
                "color": sh.get("color", "black"),
                "linewidth": _eval_expr(sh.get("linewidth", 1.5), fp),
            })
        elif kind == "text":
            text = str(sh.get("text", ""))
            for pname, pval in params.items():
                text = text.replace("{" + pname + "}", str(pval))
            out.append({
                "type": "text",
                "x": _get_num(sh, "x", fp) * scale + dx,
                "y": _get_num(sh, "y", fp) * scale + dy,
                "text": text,
                "fontsize": int(_eval_expr(sh.get("fontsize", 10), fp)),
            })
    return out


def draw_to_file(
    shape_definition: List[Dict],
    params: Dict[str, float],
    output_path: str,
    width_inches: float = 8,
    height_inches: float = 6,
    dpi: int = 150,
    title: str = "",
) -> str:
    """
    将参数化图形绘制到文件（PNG）
    :return: 输出文件绝对路径
    """
    if not HAS_MATPLOTLIB:
        raise RuntimeError("请安装 matplotlib: pip install matplotlib")
    fig, ax = plt.subplots(1, 1, figsize=(width_inches, height_inches))
    # 根据图形范围自动计算 scale，使图形尽量充满画布
    render_shapes(shape_definition, params)
    if title:
        ax.set_title(title, fontsize=12)
    fig.tight_layout()
    out = os.path.abspath(output_path)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    fig.savefig(out, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return out


def draw_to_dxf(
    shape_definition: List[Dict],
    params: Dict[str, float],
    output_path: str,
) -> str:
    """将参数化图形导出为 DXF 文件，便于在 CAD 中打开编辑。"""
    from cad_dxf import write_dxf
    return write_dxf(shape_definition, params, output_path)


def draw_to_dwg(
    shape_definition: List[Dict],
    params: Dict[str, float],
    output_path: str,
    version: str = "R2018",
) -> str:
    """将参数化图形导出为 DWG（需 ODA File Converter）。"""
    from cad_dxf import write_dwg
    return write_dwg(shape_definition, params, output_path, version=version)
