# -*- coding: utf-8 -*-
"""
CAD DXF 支持：从 DXF 导入图纸为模板、将参数化图纸导出为 DXF
依赖: pip install ezdxf
"""
import os
import re
import math
from typing import List, Dict, Any

# 与 drawing_engine 保持一致的表达式求值（含 cos/sin/sqrt/pi）
def _eval_expr(expr: Any, params: Dict[str, float]) -> float:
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


def _get_xy(e, key: str):
    """从 DXF 实体取 2D 点 (x, y)"""
    p = e.dxf.get(key)
    if p is None:
        return (0.0, 0.0)
    return (float(p.x), float(p.y))


def _doc_to_shapes(doc) -> List[Dict]:
    """从 ezdxf 文档对象提取图形列表（LINE, CIRCLE, ARC, LWPOLYLINE）"""
    msp = doc.modelspace()
    shapes = []
    for e in msp:
        if e.dxftype() == "LINE":
            start = _get_xy(e, "start")
            end = _get_xy(e, "end")
            shapes.append({
                "type": "line",
                "x1": start[0], "y1": start[1],
                "x2": end[0], "y2": end[1],
            })
        elif e.dxftype() == "CIRCLE":
            center = _get_xy(e, "center")
            r = float(e.dxf.radius)
            shapes.append({
                "type": "circle",
                "cx": center[0], "cy": center[1], "r": r,
            })
        elif e.dxftype() == "ARC":
            center = _get_xy(e, "center")
            r = float(e.dxf.radius)
            start_angle = float(e.dxf.start_angle)
            end_angle = float(e.dxf.end_angle)
            shapes.append({
                "type": "arc",
                "cx": center[0], "cy": center[1], "r": r,
                "start_angle": start_angle, "end_angle": end_angle,
            })
        elif e.dxftype() == "LWPOLYLINE":
            points = list(e.get_points("xy"))
            for i in range(len(points) - 1):
                x1, y1 = points[i][0], points[i][1]
                x2, y2 = points[i + 1][0], points[i + 1][1]
                shapes.append({"type": "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2})
            if e.closed and len(points) >= 2:
                x1, y1 = points[-1][0], points[-1][1]
                x2, y2 = points[0][0], points[0][1]
                shapes.append({"type": "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2})
    return shapes


def read_dxf(dxf_path: str) -> List[Dict]:
    """
    从 DXF 文件读取图形，转换为内部 shape_definition 列表。
    支持: LINE, CIRCLE, ARC, LWPOLYLINE（转为多段线段）
    所有数值为常数（导入后可手动改为参数名如 L、W）。
    """
    try:
        import ezdxf
    except ImportError:
        raise RuntimeError("请先安装 ezdxf: pip install ezdxf")
    doc = ezdxf.readfile(dxf_path)
    return _doc_to_shapes(doc)


def read_dwg(dwg_path: str) -> List[Dict]:
    """
    从 DWG 文件读取图形（需已安装 ODA File Converter）。
    转换逻辑与 read_dxf 相同，支持 LINE, CIRCLE, ARC, LWPOLYLINE。
    """
    try:
        from ezdxf.addons import odafc
    except ImportError:
        raise RuntimeError("请先安装 ezdxf: pip install ezdxf")
    if not odafc.is_installed():
        raise RuntimeError(
            "读取 DWG 需要先安装 ODA File Converter（免费）。\n"
            "下载地址: https://www.opendesign.com/guestfiles/oda_file_converter\n"
            "安装后默认路径: C:\\Program Files\\ODA\\ODAFileConverter\\ODAFileConverter.exe"
        )
    doc = odafc.readfile(dwg_path)
    return _doc_to_shapes(doc)


def read_cad(path: str) -> List[Dict]:
    """根据扩展名自动选择读取 DXF 或 DWG。"""
    path_lower = path.lower()
    if path_lower.endswith(".dwg"):
        return read_dwg(path)
    if path_lower.endswith(".dxf"):
        return read_dxf(path)
    raise ValueError("仅支持 .dxf 或 .dwg 文件")


def _get_doc(path: str):
    """根据扩展名打开 DXF 或 DWG，返回 ezdxf 文档对象（用于提取文字、标注等）。"""
    try:
        import ezdxf
        from ezdxf.addons import odafc
    except ImportError:
        raise RuntimeError("请先安装 ezdxf: pip install ezdxf")
    path_lower = path.lower()
    if path_lower.endswith(".dwg"):
        if not odafc.is_installed():
            raise RuntimeError(
                "读取 DWG 需要先安装 ODA File Converter（免费）。\n"
                "下载: https://www.opendesign.com/guestfiles/oda_file_converter"
            )
        return odafc.readfile(path)
    if path_lower.endswith(".dxf"):
        return ezdxf.readfile(path)
    raise ValueError("仅支持 .dxf 或 .dwg 文件")


def extract_texts_and_dimensions(path: str) -> Dict[str, Any]:
    """
    从 DXF/DWG 中提取所有文字（TEXT/MTEXT）和尺寸标注（DIMENSION）的数值与文本。
    用于从图纸中解析型号（如 CL08JA07）及参数。
    返回: {"texts": [{"content": str, "x": float, "y": float}], "dimensions": [{"value": float, "text": str, "dimtype": int, "x": float, "y": float}]}
    """
    doc = _get_doc(path)
    msp = doc.modelspace()
    texts = []
    dimensions = []
    for e in msp:
        if e.dxftype() == "TEXT":
            content = (e.dxf.get("text") or "").strip()
            if content:
                pt = _get_xy(e, "insert")
                texts.append({"content": content, "x": pt[0], "y": pt[1]})
        elif e.dxftype() == "MTEXT":
            content = (getattr(e, "text", None) or e.dxf.get("text") or "").strip()
            if content:
                pt = _get_xy(e, "insert")
                texts.append({"content": content, "x": pt[0], "y": pt[1]})
        elif e.dxftype() == "DIMENSION":
            if getattr(e, "is_dimensional_constraint", lambda: False)():
                continue
            try:
                meas = e.get_measurement()
                if hasattr(meas, "__len__") and not isinstance(meas, (int, float)):
                    val = float(meas[0]) if len(meas) > 0 else 0.0
                else:
                    val = float(meas)
            except Exception:
                val = 0.0
            dim_text = (e.dxf.get("text") or "").strip()
            pt = _get_xy(e, "text_midpoint") if e.dxf.hasattr("text_midpoint") else _get_xy(e, "defpoint")
            dimtype = e.dxf.get("dimtype", 0) & 7
            dimensions.append({
                "value": val,
                "text": dim_text,
                "dimtype": dimtype,
                "x": pt[0], "y": pt[1],
            })
    return {"texts": texts, "dimensions": dimensions}


def _build_document_from_shapes(shape_definition: List[Dict], params: Dict[str, float]):
    """
    构建 ezdxf 文档（与 write_dxf / write_dwg 共用）。
    params 可为含 float 表达式的字典（键名与模板中一致）。
    """
    try:
        import ezdxf
    except ImportError:
        raise RuntimeError("请先安装 ezdxf: pip install ezdxf")
    doc = ezdxf.new()
    msp = doc.modelspace()
    for sh in shape_definition:
        kind = (sh.get("type") or "line").lower()
        if kind == "line":
            x1 = _get_num(sh, "x1", params, 0)
            y1 = _get_num(sh, "y1", params, 0)
            x2 = _get_num(sh, "x2", params, 0)
            y2 = _get_num(sh, "y2", params, 0)
            msp.add_line((x1, y1), (x2, y2))
        elif kind == "circle":
            cx = _get_num(sh, "cx", params, 0)
            cy = _get_num(sh, "cy", params, 0)
            r = _get_num(sh, "r", params, 1)
            msp.add_circle((cx, cy), radius=r)
        elif kind == "arc":
            cx = _get_num(sh, "cx", params, 0)
            cy = _get_num(sh, "cy", params, 0)
            r = _get_num(sh, "r", params, 1)
            sa = _get_num(sh, "start_angle", params, 0)
            ea = _get_num(sh, "end_angle", params, 360)
            msp.add_arc((cx, cy), radius=r, start_angle=sa, end_angle=ea)
        elif kind == "rect":
            x = _get_num(sh, "x", params, 0)
            y = _get_num(sh, "y", params, 0)
            w = _get_num(sh, "width", params, 0)
            h = _get_num(sh, "height", params, 0)
            msp.add_line((x, y), (x + w, y))
            msp.add_line((x + w, y), (x + w, y + h))
            msp.add_line((x + w, y + h), (x, y + h))
            msp.add_line((x, y + h), (x, y))
        elif kind == "text":
            tx = _get_num(sh, "x", params, 0)
            ty = _get_num(sh, "y", params, 0)
            text = str(sh.get("text", ""))
            for pname, pval in params.items():
                text = text.replace("{" + pname + "}", str(pval))
            height = _get_num(sh, "fontsize", params, 2.5)
            msp.add_text(text, dxfattribs={"insert": (tx, ty), "height": height})
    return doc


def write_dxf(
    shape_definition: List[Dict],
    params: Dict[str, float],
    output_path: str,
) -> str:
    """
    将参数化图形写入 DXF 文件。
    支持 shape 类型: line, circle, arc, rect, text（text 在 DXF 中写入 TEXT 实体）
    """
    doc = _build_document_from_shapes(shape_definition, params)
    out = os.path.abspath(output_path)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    doc.saveas(out)
    return out


def write_dwg(
    shape_definition: List[Dict],
    params: Dict[str, float],
    output_path: str,
    version: str = "R2018",
) -> str:
    """
    将参数化图形导出为 DWG（需本机安装 ODA File Converter）。
    内部先生成 ezdxf 文档，再经 ODA 转为 DWG。
    """
    try:
        from ezdxf.addons import odafc
    except ImportError:
        raise RuntimeError("请先安装 ezdxf: pip install ezdxf")
    if not odafc.is_installed():
        raise RuntimeError(
            "导出 DWG 需要安装 ODA File Converter。\n"
            "下载: https://www.opendesign.com/guestfiles/oda_file_converter\n"
            "安装后默认: C:\\Program Files\\ODA\\ODAFileConverter\\ODAFileConverter.exe"
        )
    doc = _build_document_from_shapes(shape_definition, params)
    out = os.path.abspath(output_path)
    if not out.lower().endswith(".dwg"):
        out += ".dwg"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    odafc.export_dwg(doc, out, version=version, replace=True)
    return out
