# -*- coding: utf-8 -*-
"""
按 user_dwg.json：用「您的 DWG/DXF 母版」+ 参数 JSON 一键出图到 output/。

1. 复制 user_dwg.example.json 为 user_dwg.json
2. 把 template 改为 DWG 目录下的文件名（可用程序生成的 钢轮总图模板_参数占位.dxf，或您自己的总图）
3. 运行: python release_user_dwg.py

若 output_ext 为 dwg，需安装 ODA File Converter；否则可先用 dxf。
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_paths import DWG_TEMPLATE_DIR, ROOT
import dwg_template_fill as dtf


def main() -> int:
    cfg_path = os.path.join(ROOT, "user_dwg.json")
    example = os.path.join(ROOT, "user_dwg.example.json")
    if not os.path.isfile(cfg_path):
        if os.path.isfile(example):
            shutil.copy(example, cfg_path)
            print("已创建 user_dwg.json（可复制自 user_dwg.example.json）。若要用您自己的总图，请把文件放进 DWG 文件夹并修改 template 为对应文件名。\n")
        else:
            print("缺少 user_dwg.json，且找不到 user_dwg.example.json")
            return 1

    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    template = str(cfg.get("template", "")).strip()
    if not template:
        print("user_dwg.json 中 template 不能为空（DWG 文件夹下的文件名）")
        return 1

    if os.path.isabs(template):
        template_path = template
    else:
        template_path = os.path.join(DWG_TEMPLATE_DIR, template)

    if not os.path.isfile(template_path):
        print("找不到模板文件:", template_path)
        print("请把母版放入:", os.path.abspath(DWG_TEMPLATE_DIR))
        return 1

    params_name = str(cfg.get("params", "wheel_CL10AT03.json")).strip()
    if os.path.isabs(params_name):
        params_path = params_name
    else:
        params_path = os.path.join(ROOT, params_name)
    if not os.path.isfile(params_path):
        print("找不到参数文件:", params_path)
        return 1

    ext = str(cfg.get("output_ext", "dxf")).lower().lstrip(".")
    if ext not in ("dwg", "dxf"):
        ext = "dxf"

    base = str(cfg.get("output_basename", "")).strip()
    if not base:
        with open(params_path, "r", encoding="utf-8") as f:
            pj = json.load(f)
        base = str(pj.get("型号", pj.get("图号", "drawing"))).replace("/", "-").replace("\\", "-")

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_name = f"{base}_{ts}_下发.{ext}"
    out_path = os.path.join(ROOT, "output", out_name)

    try:
        dtf.run(template_path, params_path, out_path)
    except Exception as e:
        print("出图失败:", e)
        if ext == "dwg":
            print("提示：若未装 ODA，请把 user_dwg.json 里 output_ext 改为 dxf 再试。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
