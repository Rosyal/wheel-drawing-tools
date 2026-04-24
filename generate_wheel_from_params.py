# -*- coding: utf-8 -*-
"""
从 JSON 读取参数并自动出图（PNG/DXF/DWG）。
用法:
  python generate_wheel_from_params.py
  python generate_wheel_from_params.py wheel_input.sample.json
  python generate_wheel_from_params.py my.json --out D:\\output
  python generate_wheel_from_params.py my.json --sheet formal --format png
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wheel_drawing import export_wheel
from wheel_formal_sheet import export_formal_wheel_sheet


def load_params(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    for k in list(data.keys()):
        if k.startswith("_"):
            del data[k]
    return data


def main():
    root = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="钢轮参数 JSON → PNG/DXF")
    ap.add_argument("json_file", nargs="?", default=os.path.join(root, "wheel_input.sample.json"))
    ap.add_argument("--out", default=os.path.join(root, "output"), help="输出目录")
    ap.add_argument("--name", default="", help="输出文件名前缀（默认取型号或 wheel）")
    ap.add_argument(
        "--format",
        choices=("png", "dxf", "dwg", "all"),
        default="all",
        help="输出格式：dwg 需安装 ODA File Converter",
    )
    ap.add_argument(
        "--sheet",
        choices=("simple", "formal"),
        default="simple",
        help="simple=仅轮幅正视；formal=总图版面（正视+C-C 剖视示意+图框+技术要求）",
    )
    args = ap.parse_args()

    if not os.path.isfile(args.json_file):
        print("文件不存在:", args.json_file)
        return 1
    raw = load_params(args.json_file)
    # 传入 export_wheel 的全部键（含风孔、气门孔、偏距等）
    str_keys = ("型号", "螺栓规格", "风孔圆半径", "气门孔圆半径")
    int_keys = ("螺栓数量", "风孔数量")
    float_keys = (
        "轮幅外径", "PCD", "中心孔直径", "轮毂内孔", "螺栓孔直径",
        "圆角默认", "倒角默认", "风孔直径", "气门孔直径", "气门孔角度", "偏距ET",
        "轮辋宽度_mm", "轮辋厚度_mm", "轮辐厚度_mm",
    )
    geom = {}
    for k, v in raw.items():
        if v is None or str(v).strip() == "":
            continue
        if k in str_keys:
            geom[k] = str(v).strip()
        elif k in int_keys:
            geom[k] = int(float(v))
        elif k in float_keys:
            geom[k] = float(v)
        elif k in ("_说明",):
            pass
        elif k not in geom:
            # 其余字段原样保留（如备注、材质等字符串）
            if isinstance(v, (int, float)):
                geom[k] = v
            else:
                geom[k] = v
    base = args.name.strip() or str(geom.get("型号", "wheel")).replace("/", "-")
    from datetime import datetime
    base = f"{base}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    fmt = args.format
    png = fmt in ("png", "all")
    dxf = fmt in ("dxf", "all")
    dwg = fmt in ("dwg", "all")
    if args.sheet == "formal":
        full = dict(raw)
        full.update(geom)
        png_path, dxf_path, dwg_path = export_formal_wheel_sheet(
            full, args.out, base, png=png, dxf=dxf, dwg=dwg
        )
    else:
        png_path, dxf_path, dwg_path = export_wheel(geom, args.out, base, png=png, dxf=dxf, dwg=dwg)
    # 保存完整参数副本
    meta_path = os.path.join(args.out, base + "_params.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, indent=2)
    print("PNG:", png_path or "(未生成)")
    print("DXF:", dxf_path or "(未生成)")
    print("DWG:", dwg_path or "(未生成)")
    print("参数副本:", meta_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
