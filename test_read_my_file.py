# -*- coding: utf-8 -*-
"""
测试读取桌面上的 CAD 文件：12寸更新汇总(2).dwg
用法: python test_read_my_file.py
      或: python test_read_my_file.py "C:\...\你的文件.dwg"
"""
import os
import sys

# 项目根目录加入路径
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)


def main():
    # 支持命令行传入路径，否则用桌面默认文件
    if len(sys.argv) >= 2:
        path = os.path.abspath(sys.argv[1])
    else:
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        filename = "12寸更新汇总(2).dwg"
        path = os.path.join(desktop, filename)

    print("=" * 50)
    print("测试读取 CAD 文件")
    print("=" * 50)
    print("目标路径:", path)
    print("文件存在:", os.path.isfile(path))
    print()

    if not os.path.isfile(path):
        print("错误: 未找到该文件。")
        print("请确认路径，或运行: python test_read_my_file.py \"你的文件完整路径\"")
        return

    try:
        import cad_dxf as cad
    except ImportError as e:
        print("错误: 无法导入 cad_dxf（需要先安装 ezdxf）")
        print("请在本机执行: pip install ezdxf")
        print("或: pip install -r requirements.txt")
        return

    # DWG 需要 ODA File Converter
    ext = os.path.splitext(path)[1].lower()
    if ext == ".dwg":
        try:
            from ezdxf.addons import odafc
            if not odafc.is_installed():
                print("错误: 读取 DWG 需要先安装 ODA File Converter（免费）")
                print("下载: https://www.opendesign.com/guestfiles/oda_file_converter")
                return
        except Exception as e:
            print("检查 ODA 时出错:", e)
            return

    try:
        shapes = cad.read_cad(path)
    except Exception as e:
        print("读取失败:")
        print(type(e).__name__, ":", e)
        return

    # 统计各类型数量
    by_type = {}
    for s in shapes:
        t = s.get("type", "?")
        by_type[t] = by_type.get(t, 0) + 1

    print("读取成功!")
    print("图形总数:", len(shapes))
    print("按类型统计:", by_type)
    print()

    # 前几条样例
    print("前 5 个图形样例:")
    for i, s in enumerate(shapes[:5]):
        print("  ", i + 1, s)
    if len(shapes) > 5:
        print("  ...")
    print()
    print("测试通过，可以正常读取您的文件数据。")


if __name__ == "__main__":
    main()
