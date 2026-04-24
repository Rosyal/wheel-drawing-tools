# -*- coding: utf-8 -*-
"""
PDF 图纸识别：提取文字、按页拆分、字块坐标（便于与钢轮参数关键词匹配）。
依赖: pip install pymupdf
若为纯扫描件（无文字层），需 OCR，见 pdf_read 文档说明。
"""
import os
import re
from typing import List, Dict, Any, Optional


def _ensure_fitz():
    try:
        import fitz  # PyMuPDF
        return fitz
    except ImportError:
        raise RuntimeError("请先安装 PyMuPDF: pip install pymupdf")


def extract_text_full(pdf_path: str) -> str:
    """提取整份 PDF 的全部文本（拼接）。"""
    fitz = _ensure_fitz()
    doc = fitz.open(pdf_path)
    try:
        parts = []
        for page in doc:
            parts.append(page.get_text())
        return "\n".join(parts)
    finally:
        doc.close()


def extract_pages(pdf_path: str) -> List[Dict[str, Any]]:
    """
    按页提取文本与简单结构。
    每页: page_no, text, char_count, width, height
    """
    fitz = _ensure_fitz()
    doc = fitz.open(pdf_path)
    out = []
    try:
        for i, page in enumerate(doc):
            text = page.get_text()
            rect = page.rect
            out.append({
                "page_no": i + 1,
                "text": text,
                "char_count": len(text.strip()),
                "width": float(rect.width),
                "height": float(rect.height),
            })
    finally:
        doc.close()
    return out


def extract_words(pdf_path: str, page_index: int = 0) -> List[Dict[str, Any]]:
    """
    提取指定页中每个词及其边界框 (x0,y0,x1,y1)，用于定位标注。
    page_index 从 0 开始。
    """
    fitz = _ensure_fitz()
    doc = fitz.open(pdf_path)
    try:
        if page_index < 0 or page_index >= len(doc):
            raise ValueError(f"页码越界: {page_index}, 共 {len(doc)} 页")
        page = doc[page_index]
        words = page.get_text("words")  # list of (x0,y0,x1,y1, word, block_no, line_no, word_no)
        result = []
        for w in words:
            result.append({
                "text": w[4],
                "bbox": [float(w[0]), float(w[1]), float(w[2]), float(w[3])],
            })
        return result
    finally:
        doc.close()


def extract_blocks(pdf_path: str, page_index: int = 0) -> List[Dict[str, Any]]:
    """提取指定页的文本块（含大致区域）。"""
    fitz = _ensure_fitz()
    doc = fitz.open(pdf_path)
    try:
        page = doc[page_index]
        blocks = page.get_text("blocks")  # (x0,y0,x1,y1,text, block_no, block_type)
        out = []
        for b in blocks:
            if len(b) >= 5:
                out.append({
                    "bbox": [float(b[0]), float(b[1]), float(b[2]), float(b[3])],
                    "text": (b[4] or "").strip(),
                })
        return out
    finally:
        doc.close()


def list_pdf_files(directory: str) -> List[str]:
    """列出目录下所有 .pdf（不递归）。"""
    if not os.path.isdir(directory):
        return []
    out = []
    for name in sorted(os.listdir(directory)):
        if name.lower().endswith(".pdf"):
            out.append(os.path.join(directory, name))
    return out


def pdf_page_count(pdf_path: str) -> int:
    fitz = _ensure_fitz()
    doc = fitz.open(pdf_path)
    try:
        return len(doc)
    finally:
        doc.close()


def infer_keywords_from_text(text: str) -> Dict[str, Any]:
    """
    从图纸文字中粗提钢轮相关线索（与 DWG 解析逻辑类似，仅辅助）。
    """
    hints: Dict[str, Any] = {"raw_snippets": []}
    # φ 数字
    for m in re.finditer(r"[φΦ]\s*(\d+\.?\d*)", text):
        hints["raw_snippets"].append({"type": "diameter_phi", "value": float(m.group(1))})
    if re.search(r"PCD", text, re.I):
        m = re.search(r"PCD\s*[×xX]?\s*(\d+\.?\d*)", text, re.I)
        if m:
            hints["PCD_mm_hint"] = float(m.group(1))
    if "M12" in text or "M14" in text:
        hints["bolt_spec_hint"] = "M12" if "M12" in text else "M14"
    for model in re.findall(r"CL\d{2}[A-Z]{2}\d{2}", text, re.I):
        hints["model_hint"] = model.upper()
    return hints
