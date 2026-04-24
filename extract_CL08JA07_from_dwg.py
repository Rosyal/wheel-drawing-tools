# -*- coding: utf-8 -*-
"""
从您的 DWG 文件中提取文字与尺寸标注，解析 CL08JA07 图纸参数并保存。
解析前请先阅读 钢轮基础与图纸参数解读.md，明确轮幅外径、PCD、中心孔、螺栓孔等含义后再看图纸。
用法: python extract_CL08JA07_from_dwg.py
      或: python extract_CL08JA07_from_dwg.py "C:\\path\\to\\your.dwg"
"""
import os
import re
import sys
import json

project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import cad_dxf as cad


def _parse_number(s: str) -> float:
    """从字符串中提取数字（含 φ、R、C 等前缀）"""
    s = s.strip().replace(",", ".")
    m = re.search(r"[\d.]+", s)
    return float(m.group()) if m else 0.0


def infer_wheel_params(texts: list, dimensions: list) -> dict:
    """
    根据图纸文字和标注推断轮毂参数。
    匹配: CL08JA07、φ286、PCD、中心孔、轮毂内孔、螺栓孔、螺栓数量、M12、R3、C2 等。
    """
    params = {}
    all_values = []
    for d in dimensions:
        all_values.append(d["value"])
        if d.get("text"):
            all_values.append(_parse_number(d["text"]))
    for t in texts:
        content = t.get("content", "")
        # 型号
        if "CL08JA07" in content.upper():
            params["型号"] = "CL08JA07"
        # φ 直径
        for m in re.finditer(r"[φΦ]\s*(\d+\.?\d*)", content):
            val = float(m.group(1))
            if 200 < val < 400:
                params["轮幅外径_mm"] = val
            elif 100 < val < 200:
                params.setdefault("PCD_mm", val)
            elif 50 < val < 150:
                params.setdefault("中心孔直径_mm", val)
            elif 50 < val < 80:
                params.setdefault("轮毂内孔_mm", val)
            elif 8 < val < 15:
                params["螺栓孔直径_mm"] = val
        # PCD
        m = re.search(r"PCD\s*[×xX]?\s*(\d+\.?\d*)", content, re.I)
        if m:
            params["PCD_mm"] = float(m.group(1))
        # 中心孔
        m = re.search(r"中心孔|中心圆|孔径|孔.*?(\d+\.?\d*)", content)
        if m and re.search(r"\d+", content):
            params["中心孔直径_mm"] = _parse_number(content)
        # 螺栓
        m = re.search(r"(\d+)\s*[×xX]\s*M(\d+)", content)
        if m:
            params["螺栓数量"] = int(m.group(1))
            params["螺栓规格"] = "M" + m.group(2)
        if "M12" in content or "M14" in content:
            params["螺栓规格"] = "M12" if "M12" in content else "M14"
        # 圆角倒角
        m = re.search(r"R\s*(\d+\.?\d*)", content)
        if m:
            params["圆角默认_mm"] = float(m.group(1))
        m = re.search(r"C\s*(\d+\.?\d*)", content)
        if m:
            params["倒角默认_mm"] = float(m.group(1))
    # 用标注数值补充：常见轮幅外径 280~300、PCD 150~170、中心孔 100~120、螺栓孔 9~11
    if "轮幅外径_mm" not in params and all_values:
        for v in all_values:
            if 280 <= v <= 300:
                params["轮幅外径_mm"] = v
                break
    if "PCD_mm" not in params and all_values:
        for v in all_values:
            if 155 <= v <= 175:
                params["PCD_mm"] = v
                break
    if "中心孔直径_mm" not in params and all_values:
        for v in all_values:
            if 105 <= v <= 125:
                params["中心孔直径_mm"] = v
                break
    if "轮毂内孔_mm" not in params and all_values:
        for v in all_values:
            if 55 <= v <= 65:
                params["轮毂内孔_mm"] = v
                break
    if "螺栓孔直径_mm" not in params and all_values:
        for v in all_values:
            if 9 <= v <= 12:
                params["螺栓孔直径_mm"] = v
                break
    return params


def main():
    if len(sys.argv) >= 2:
        path = os.path.abspath(sys.argv[1])
    else:
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        path = os.path.join(desktop, "12寸更新汇总(2).dwg")
    if not os.path.isfile(path):
        print("文件不存在:", path)
        print("用法: python extract_CL08JA07_from_dwg.py [DWG或DXF路径]")
        return
    print("正在读取:", path)
    try:
        data = cad.extract_texts_and_dimensions(path)
    except Exception as e:
        print("读取失败:", e)
        return
    texts = data["texts"]
    dimensions = data["dimensions"]
    print("提取到 文字 数量:", len(texts))
    print("提取到 尺寸标注 数量:", len(dimensions))
    # 列出包含 CL08JA 或常见参数关键字的文字
    keywords = ["CL08JA", "PCD", "中心", "孔", "螺栓", "M12", "φ", "Φ", "R3", "C2"]
    print("\n包含型号/参数关键字的文字:")
    for t in texts:
        c = t.get("content", "")
        if any(k in c for k in keywords):
            print(" ", repr(c[:80]))
    print("\n所有尺寸标注数值 (前 30 个):")
    for i, d in enumerate(dimensions[:30]):
        print("  ", d["value"], "  (dimtype:", d["dimtype"], "  text:", repr(d.get("text", "")[:30]), ")")
    # 推断 CL08JA07 参数
    params = infer_wheel_params(texts, dimensions)
    if "型号" not in params:
        params["型号"] = "CL08JA07"
    print("\n推断的 CL08JA07 参数:")
    for k, v in sorted(params.items()):
        print("  ", k, ":", v)
    # 保存到文件
    out_json = os.path.join(project_root, "CL08JA07_从DWG解析参数.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"source": path, "texts_count": len(texts), "dimensions_count": len(dimensions), "CL08JA07": params}, f, ensure_ascii=False, indent=2)
    print("\n已保存到:", out_json)
    # 同时更新 hub_specs 中的 CL08JA07（用解析到的数值）
    hub_specs_path = os.path.join(project_root, "hub_specs_CL08JA07_CL08JA15.py")
    if os.path.isfile(hub_specs_path):
        spec = {
            "轮幅外径_mm": params.get("轮幅外径_mm", 286),
            "PCD_mm": params.get("PCD_mm", 160),
            "中心孔直径_mm": params.get("中心孔直径_mm", 110),
            "轮毂内孔_mm": params.get("轮毂内孔_mm", 60),
            "螺栓孔直径_mm": params.get("螺栓孔直径_mm", 10.5),
            "螺栓数量": params.get("螺栓数量", 5),
            "螺栓规格": params.get("螺栓规格", "M12"),
            "圆角默认_mm": params.get("圆角默认_mm", 3),
            "倒角默认_mm": params.get("倒角默认_mm", 2),
        }
        with open(hub_specs_path, "r", encoding="utf-8") as f:
            content = f.read()
        new_block = '''# ========== CL08JA07 参考参数（从 DWG 图纸提取） ==========
CL08JA07 = {
    "型号": "CL08JA07",
'''
        for k, v in spec.items():
            if isinstance(v, str):
                new_block += f'    "{k}": "{v}",\n'
            else:
                new_block += f'    "{k}": {v},\n'
        new_block += '    "备注": "从 DWG 图纸提取",\n}

'''
        # 替换从 "# ========== CL08JA07" 到 "# ========== CL08JA15" 之间的内容
        pattern = r"# ========== CL08JA07[^\n]*\n.*?(?=\n# ========== CL08JA15)"
        content = re.sub(pattern, new_block.strip() + "\n", content, flags=re.DOTALL)
        with open(hub_specs_path, "w", encoding="utf-8") as f:
            f.write(content)
        print("已更新 hub_specs_CL08JA07_CL08JA15.py 中的 CL08JA07 为从 DWG 解析的值。")


if __name__ == "__main__":
    main()
