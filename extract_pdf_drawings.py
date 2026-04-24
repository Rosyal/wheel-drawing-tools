# -*- coding: utf-8 -*-
"""
批量识别 PDF 图纸：扫描 PDF 文件夹，按页提取文字并保存 JSON。
用法:
  python extract_pdf_drawings.py
  python extract_pdf_drawings.py "D:\\my\\folder"
  python extract_pdf_drawings.py --file "某张图.pdf"
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pdf_read as pr


def process_file(pdf_path: str, out_dir: str) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(pdf_path))[0]
    pages = pr.extract_pages(pdf_path)
    full_text = pr.extract_text_full(pdf_path)
    hints = pr.infer_keywords_from_text(full_text)
    result = {
        "source_pdf": os.path.abspath(pdf_path),
        "page_count": len(pages),
        "pages": pages,
        "full_text_preview": full_text[:8000],
        "keyword_hints": hints,
    }
    out_json = os.path.join(out_dir, base + "_extracted.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    # 第一页词坐标（便于后续精确定位）
    try:
        if pr.pdf_page_count(pdf_path) > 0:
            words = pr.extract_words(pdf_path, 0)
            wpath = os.path.join(out_dir, base + "_page1_words.json")
            with open(wpath, "w", encoding="utf-8") as f:
                json.dump(words[:500], f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return result


def main():
    root = os.path.dirname(os.path.abspath(__file__))
    default_pdf_dir = os.path.join(root, "PDF")
    ap = argparse.ArgumentParser(description="识别 PDF 图纸文字")
    ap.add_argument("folder", nargs="?", default=default_pdf_dir, help="含 PDF 的文件夹")
    ap.add_argument("--file", help="只处理单个 PDF")
    ap.add_argument("--out", default=os.path.join(root, "output", "pdf_extracted"), help="JSON 输出目录")
    args = ap.parse_args()

    files = []
    if args.file:
        if os.path.isfile(args.file):
            files = [args.file]
        else:
            print("文件不存在:", args.file)
            return 1
    else:
        files = pr.list_pdf_files(args.folder)
        if not files:
            print("未找到 PDF 文件。目录:", os.path.abspath(args.folder))
            print("请将图纸 PDF 放入该文件夹，或使用 --file 指定文件。")
            return 1

    print("将处理", len(files), "个 PDF →", os.path.abspath(args.out))
    for p in files:
        try:
            process_file(p, args.out)
            print("  OK:", os.path.basename(p))
        except Exception as e:
            print("  失败:", os.path.basename(p), e)
    print("完成。JSON 保存在:", os.path.abspath(args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
