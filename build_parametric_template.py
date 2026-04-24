# -*- coding: utf-8 -*-
"""
生成「钢轮总图」参数化 DXF 母版：图中文字为 {{键名}}，与 wheel_*.json / dwg_template_fill.py 一致。
运行: python build_parametric_template.py
输出: DWG/钢轮总图模板_参数占位.dxf（可用 AutoCAD/中望打开，另存为 DWG）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config_paths import DWG_TEMPLATE_DIR


def _rect(msp, x0: float, y0: float, x1: float, y1: float, lw: int = 25) -> None:
    for (a, b), (c, d) in (
        ((x0, y0), (x1, y0)),
        ((x1, y0), (x1, y1)),
        ((x1, y1), (x0, y1)),
        ((x0, y1), (x0, y0)),
    ):
        msp.add_line((a, b), (c, d), dxfattribs={"lineweight": lw})


def _txt(msp, x: float, y: float, s: str, h: float = 2.5) -> None:
    msp.add_text(s, dxfattribs={"insert": (x, y), "height": h})


def _mtext(msp, x: float, y: float, s: str, h: float = 2.2, width: float = 160) -> None:
    try:
        msp.add_mtext(
            s,
            dxfattribs={
                "insert": (x, y),
                "char_height": h,
                "width": width,
                "style": "Standard",
            },
        )
    except Exception:
        _txt(msp, x, y, s[:200], h)


def main() -> int:
    try:
        import ezdxf
    except ImportError:
        print("请先: pip install ezdxf")
        return 1

    os.makedirs(DWG_TEMPLATE_DIR, exist_ok=True)
    out = os.path.join(DWG_TEMPLATE_DIR, "钢轮总图模板_参数占位.dxf")

    doc = ezdxf.new("R2010", setup=True)
    msp = doc.modelspace()

    # 单位按 mm 绘制，图框 A3 横放 420x297
    W, H = 420.0, 297.0
    m = 12.0  # 边距
    _rect(msp, 0, 0, W, H, lw=40)
    _rect(msp, m, m, W - m, H - m, lw=18)

    # 标题
    _txt(msp, W / 2 - 80, H - 28, "钢制车轮总成（参数化模板）", 5.0)
    _txt(msp, m + 8, H - 48, "图号：{{图号}}", 3.5)
    _txt(msp, m + 8, H - 62, "型号：{{型号}}    规格型号：{{规格型号}}", 3.0)
    _txt(msp, m + 8, H - 76, "物料名称：{{物料名称}}    存货编码：{{存货编码}}", 2.8)
    _txt(msp, m + 8, H - 90, "单位名称：{{单位名称}}    客户图号：{{客户图号}}", 2.8)

    # 主绘图区示意框
    gx0, gy0, gx1, gy1 = 28, 105, 392, 248
    _rect(msp, gx0, gy0, gx1, gy1, lw=15)
    _txt(msp, gx0 + 8, gy1 - 12, "正视图（请补几何或插入块）", 2.8)
    _txt(msp, gx0 + 8, gy0 + 8, "剖视 C-C（请补断面）", 2.8)

    # 几何参数表（左）
    ty = 98
    _txt(msp, m + 8, ty, "主要参数（与 JSON 键名一致，出图时整段替换）", 2.8)
    ty -= 10
    lines = [
        "轮幅外径={{轮幅外径}}  PCD={{PCD}}  中心孔直径={{中心孔直径}}  轮毂内孔={{轮毂内孔}}",
        "螺栓孔直径={{螺栓孔直径}}  螺栓数量={{螺栓数量}}  螺栓规格={{螺栓规格}}  偏距ET={{偏距ET}}",
        "风孔数量={{风孔数量}}  风孔直径={{风孔直径}}  气门孔直径={{气门孔直径}}  气门孔角度={{气门孔角度}}",
        "圆角默认={{圆角默认}}  倒角默认={{倒角默认}}  定位方式={{定位方式}}",
        "轮辋材质={{轮辋材质}}  轮辐材质={{轮辐材质}}  重量_kg={{重量_kg}}",
    ]
    for line in lines:
        _txt(msp, m + 8, ty, line, 2.2)
        ty -= 8

    ty -= 4
    _mtext(msp, m + 8, ty, "备注：{{备注}}", 2.2, 180)
    ty -= 22

    # 明细表 BOM
    _txt(msp, m + 8, 88, "明细表（占位符与 JSON 键一致）", 2.8)
    bom_y = 78
    headers = "序号  代号  名称  材料  数量  单重(kg)"
    _txt(msp, m + 8, bom_y, headers, 2.2)
    bom_y -= 8
    _txt(msp, m + 8, bom_y, "1  {{轮辐编号_轮幅}}  轮辐  {{轮辐材质}}  1  {{轮辐重_kg}}", 2.2)
    bom_y -= 8
    _txt(msp, m + 8, bom_y, "2  {{轮辋编号}}  轮辋  {{轮辋材质}}  1  {{轮辋重_kg}}", 2.2)
    bom_y -= 8
    _txt(msp, m + 8, bom_y, "（扩展：轮辋图号={{轮辋图号}}  轮辐图号={{轮辐图号}}  轮辐编号_轮辐={{轮辐编号_轮辐}}）", 2.0)

    # 右下角标题栏
    tx0, ty0 = 268, 18
    _rect(msp, tx0, ty0, W - m, 78, lw=18)
    _txt(msp, tx0 + 6, 68, "图号 {{图号}}", 3.0)
    _txt(msp, tx0 + 6, 56, "名称 {{物料名称}}", 2.5)
    _txt(msp, tx0 + 6, 44, "规格 {{规格型号}}", 2.5)
    _txt(msp, tx0 + 6, 32, "重量 {{重量_kg}}", 2.5)
    _txt(msp, tx0 + 6, 20, "设计____ 校对____ 审核____ 日期____", 2.2)

    # 分区网格标注（示意）
    _txt(msp, 8, 8, "1 2 3 4 5 6 7 8", 2.0)
    _txt(msp, 8, 260, "A B C D E F", 2.0)

    doc.saveas(out)
    print("已生成:", os.path.abspath(out))
    print("填充示例:")
    print('  python dwg_template_fill.py --template "' + out + '" --params wheel_CL10AT03.json --out output\\\\CL10AT03_下发.dxf')
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
