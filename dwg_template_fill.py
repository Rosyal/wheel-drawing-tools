# -*- coding: utf-8 -*-
"""
从企业 DWG 母版直出可下发图纸：按 JSON 键替换图中占位符（{{键}} 或 __键__），另存 DWG。
依赖：ezdxf + ODA File Converter（读写 DWG）。

用法:
  python dwg_template_fill.py --template DWG\\母版.dwg --params wheel_CL10AT03.json --out output\\下发.dwg

模板中请预先放置与 JSON 键名一致的占位符，例如 {{图号}}、{{规格型号}}。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _load_mapping(path: str) -> Dict[str, str]:
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    out: Dict[str, str] = {}
    for k, v in raw.items():
        if k.startswith("_"):
            continue
        if v is None:
            continue
        s = str(v).strip()
        if s == "":
            continue
        out[str(k)] = s
    return out


def _replace_one(text: str, key: str, value: str) -> str:
    for a, b in ((f"{{{{{key}}}}}", value), (f"__{key}__", value)):
        if a in text:
            text = text.replace(a, b)
    return text


def _apply_mapping(text: str, mapping: Dict[str, str]) -> str:
    if not text:
        return text
    for k, v in mapping.items():
        text = _replace_one(text, k, v)
    return text


def _ensure_odafc():
    try:
        from ezdxf.addons import odafc
    except ImportError:
        raise RuntimeError("请先安装: pip install ezdxf")
    if not odafc.is_installed():
        raise RuntimeError(
            "读写 DWG 需要 ODA File Converter。\n"
            "https://www.opendesign.com/guestfiles/oda_file_converter"
        )
    return odafc


def _open_doc(path: str):
    path = os.path.abspath(path)
    ext = os.path.splitext(path)[1].lower()
    import ezdxf
    if ext == ".dxf":
        return ezdxf.readfile(path)
    _ensure_odafc()
    from ezdxf.addons import odafc
    return odafc.readfile(path)


def _save_dwg(doc, path: str) -> None:
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    if path.lower().endswith(".dxf"):
        doc.saveas(path)
        return
    from ezdxf.addons import odafc
    if not odafc.is_installed():
        raise RuntimeError("导出 DWG 需要 ODA File Converter")
    odafc.export_dwg(doc, path, version="R2018", replace=True)


def _set_mtext_text(entity, new_text: str) -> None:
    try:
        if hasattr(entity, "set_text"):
            entity.set_text(new_text)
            return
    except Exception:
        pass
    try:
        entity.dxf.text = new_text
    except Exception:
        pass


def _process_entity(e, mapping: Dict[str, str]) -> int:
    """处理单个实体，返回发生的替换次数。"""
    n = 0
    t = e.dxftype()
    if t == "TEXT":
        old = e.dxf.text or ""
        new = _apply_mapping(old, mapping)
        if new != old:
            e.dxf.text = new
            n += 1
    elif t == "MTEXT":
        try:
            if hasattr(e, "plain_text"):
                old = e.plain_text()
            elif hasattr(e, "text"):
                old = e.text
            else:
                old = getattr(e.dxf, "text", "") or ""
        except Exception:
            old = getattr(e.dxf, "text", "") or ""
        new = _apply_mapping(str(old), mapping)
        if new != str(old):
            _set_mtext_text(e, new)
            n += 1
    elif t == "INSERT":
        try:
            for att in e.attribs:
                old = att.dxf.text or ""
                new = _apply_mapping(old, mapping)
                if new != old:
                    att.dxf.text = new
                    n += 1
        except Exception:
            pass
    elif t == "ATTDEF":
        try:
            old = e.dxf.text or ""
            new = _apply_mapping(old, mapping)
            if new != old:
                e.dxf.text = new
                n += 1
        except Exception:
            pass
    return n


def fill_document(doc, mapping: Dict[str, str], include_blocks: bool = True) -> int:
    """
    遍历模型空间、图纸空间，以及块定义（标题栏等常在块内）。
    替换 TEXT / MTEXT / ATTDEF / INSERT 属性中的占位符。
    """
    count = 0

    def one_layout(layout):
        nonlocal count
        for e in layout:
            count += _process_entity(e, mapping)

    one_layout(doc.modelspace())
    try:
        for layout in doc.layouts:
            if getattr(layout, "name", "") == "Model":
                continue
            one_layout(layout)
    except Exception:
        pass

    if include_blocks:
        try:
            for block in doc.blocks:
                name = getattr(block, "name", "") or ""
                if name.startswith("*"):
                    continue
                for e in block:
                    count += _process_entity(e, mapping)
        except Exception:
            pass

    return count


def run(template: str, params_path: str, out: str) -> None:
    mapping = _load_mapping(params_path)
    if not mapping:
        raise ValueError("参数 JSON 无有效键值")
    doc = _open_doc(template)
    n = fill_document(doc, mapping)
    _save_dwg(doc, out)
    print("占位符替换次数（近似）:", n)
    print("已保存:", os.path.abspath(out))


def main() -> int:
    ap = argparse.ArgumentParser(description="DWG/DXF 模板 + JSON → 另存图纸")
    ap.add_argument("--template", "-t", required=True, help="模板 .dwg 或 .dxf")
    ap.add_argument("--params", "-p", required=True, help="参数 JSON")
    ap.add_argument("--out", "-o", required=True, help="输出 .dwg（或 .dxf）")
    args = ap.parse_args()
    try:
        run(args.template, args.params, args.out)
    except Exception as e:
        print("失败:", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
