# -*- coding: utf-8 -*-
"""
检查自动出图所需环境：Python 包、可选 ODA（读 DWG）。
运行: python check_environment.py
"""
import sys

def main():
    print("=" * 50)
    print("自动出图环境检查")
    print("=" * 50)
    print("Python:", sys.version.split()[0])
    ok = True

    def check_mod(name, pip_name=None):
        nonlocal ok
        try:
            __import__(name)
            print(f"[OK] {name}")
            return True
        except ImportError:
            print(f"[缺] {name}  请执行: pip install {pip_name or name}")
            ok = False
            return False

    check_mod("matplotlib")
    check_mod("PIL", "Pillow")
    check_mod("ezdxf")
    check_mod("fitz", "pymupdf")

    try:
        from ezdxf.addons import odafc
        if odafc.is_installed():
            print("[OK] ODA File Converter（已安装，可读取 DWG）")
        else:
            print("[提示] ODA File Converter 未检测到，仅可读取 DXF；读 DWG 请安装 ODA（见 安装ODA_File_Converter说明.md）")
    except Exception as e:
        print("[提示] 无法检测 ODA:", e)

    print("=" * 50)
    if ok:
        print("结论：核心环境满足 PNG/DXF 出图与 DXF 导入。")
    else:
        print("结论：请先 pip install -r requirements.txt")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
