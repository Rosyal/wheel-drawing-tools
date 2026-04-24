# -*- coding: utf-8 -*-
"""
列出 DWG 模板目录下的 .dwg，并尝试用 ezdxf+ODA 读取首个文件的部分信息（验证环境）。
用法: python scan_dwg_templates.py
      python scan_dwg_templates.py "E:\\自动画图\\DWG"
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_paths import DWG_TEMPLATE_DIR


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else DWG_TEMPLATE_DIR
    folder = os.path.abspath(folder)
    if not os.path.isdir(folder):
        print("目录不存在:", folder)
        return 1

    dwgs = sorted(
        f for f in os.listdir(folder) if f.lower().endswith(".dwg")
    )
    print("目录:", folder)
    print("DWG 文件数量:", len(dwgs))
    if not dwgs:
        return 0
    for i, name in enumerate(dwgs[:30]):
        path = os.path.join(folder, name)
        print(f"  [{i+1}] {name}  ({os.path.getsize(path)} bytes)")
    if len(dwgs) > 30:
        print(f"  ... 共 {len(dwgs)} 个，仅列出前 30 个")

    first = os.path.join(folder, dwgs[0])
    print("\n尝试读取（需 ODA File Converter）:", dwgs[0])
    try:
        from ezdxf.addons import odafc
    except ImportError:
        print("未安装 ezdxf")
        return 1
    if not odafc.is_installed():
        print("ODA File Converter 未安装，无法解析 DWG。请安装后重试。")
        print("https://www.opendesign.com/guestfiles/oda_file_converter")
        return 0

    import ezdxf
    doc = odafc.readfile(first)
    msp = doc.modelspace()
    n = len(list(msp))
    texts = []
    for e in msp:
        if e.dxftype() in ("TEXT", "MTEXT"):
            try:
                t = e.dxf.text if e.dxftype() == "TEXT" else getattr(e, "text", "") or ""
                t = (t or "").strip()
                if t and len(t) < 120:
                    texts.append(t[:80])
            except Exception:
                pass
        if len(texts) >= 15:
            break
    print("模型空间实体数(约):", n)
    print("抽取的文字样例（前若干条）:")
    for t in texts[:15]:
        print(" ", t)
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
