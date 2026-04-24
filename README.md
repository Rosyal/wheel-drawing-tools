# 参数化图纸存储与自动绘图

用数据库存储图纸模板，输入新参数即可自动生成图纸。

## 功能

- **图纸模板**：每种模板对应一套图形定义（矩形、圆、圆弧、线段、文字）和参数（如长度 L、宽度 W）
- **数据库**：SQLite 存储模板与每次生成的记录
- **自动绘图**：选择模板、填写参数，一键生成 **PNG**、**DXF** 或 **DWG**（DWG 需本机安装 ODA File Converter）
- **CAD 支持**：可从 **DXF 或 DWG** 导入图纸为模板（带“比例”参数）。DWG 需先安装免费工具 [ODA File Converter](https://www.opendesign.com/guestfiles/oda_file_converter)（**安装步骤见 `安装ODA_File_Converter说明.md`**，管理员 PowerShell 可用 `scripts/install_oda_file_converter.ps1`）。导出时可选择 DXF 便于在 AutoCAD 等软件中编辑。
- **PDF 图纸**：将 PDF 放入 **`PDF/`** 文件夹，运行 `python extract_pdf_drawings.py` 提取文字与坐标；详见 **`PDF识别说明.md`**（依赖 **PyMuPDF**）。

**钢轮图纸**：请先读 **`钢轮基础与图纸参数解读.md`**；识图时必须按 **`识图参数确认清单.md`** 逐项核对 **23 项常用参数**（材质、偏距、轴管、轴承、油封、螺孔与 PCD、中心孔、风孔、气门孔等），模板见 `wheel_params_checklist.py`。再使用“从 CAD 导入”或解析脚本。

**需要你补充的内容**：请按 **`待补充资料清单.md`** 填写（公司范围、23 项参数、图纸格式、标准、参考 DWG、自动化目标等），便于对齐出图规则与开发优先级。

## 环境与安装

- Python 3.8+
- 安装依赖：`pip install -r requirements.txt`
- 环境自检：`python check_environment.py`
- **钢轮自动出图**、**尚缺资料与环境**：见 **`环境与自动出图说明.md`**

## 使用步骤

1. **首次运行：初始化示例模板（可选）**

   ```bash
   python init_samples.py
   ```

   会创建三个示例：矩形板、圆盘、圆角矩形。

2. **启动图形界面**

   ```bash
   python main.py
   ```

3. **模板出图**（标签页「模板出图」）：
   - 左侧选择「图纸模板」；可点击「从 CAD 导入 (DXF/DWG)…」导入模板（DWG 需 ODA File Converter）
   - 右侧修改参数，选择 PNG 或 DXF，输出目录，「生成图纸」

4. **钢轮快速出图**（标签页「钢轮快速出图」）：
   - 输入型号、轮幅外径、PCD、中心孔、轮毂内孔、螺栓孔直径、螺栓数量等 → 选 PNG / DXF / PNG+DXF → **生成轮幅正视图**
   - 可从 **`wheel_input.sample.json`** 载入参数；或命令行：`python generate_wheel_from_params.py my.json`

5. 输出默认在 `output/` 目录；钢轮出图会同时保存 **`_params.json`** 参数副本。

## 如何添加自己的图纸模板

在代码中调用 `database.add_template()`，例如：

```python
import database as db
db.init_db()
db.add_template(
    name="我的零件",
    description="说明文字",
    shape_definition=[
        {"type": "rect", "x": 0, "y": 0, "width": "L", "height": "H", "facecolor": "#E8E8E8", "edgecolor": "black"},
        {"type": "circle", "cx": "L/2", "cy": "H/2", "r": "R", "facecolor": "white", "edgecolor": "black"},
    ],
    parameters=[
        {"param_name": "L", "default_value": 100, "unit": "mm"},
        {"param_name": "H", "default_value": 50, "unit": "mm"},
        {"param_name": "R", "default_value": 10, "unit": "mm"},
    ],
)
```

图形类型说明：

- **rect**：矩形 — `x, y, width, height`，可用参数名如 `L`, `W`
- **circle**：圆 — `cx, cy, r`
- **arc**：圆弧 — `cx, cy, r, start_angle, end_angle`（角度制）
- **line**：线段 — `x1, y1, x2, y2`
- **text**：文字 — `x, y, text`，文字中可用 `{参数名}` 显示参数值

尺寸和坐标都可以写表达式，如 `L/2`、`L+10`。

## 使用 DWG 文件（如桌面上的 12寸更新汇总(2).dwg）

- **DXF**：直接支持，无需额外安装。
- **DWG**：需先安装 **ODA File Converter**（免费）：
  1. 打开 https://www.opendesign.com/guestfiles/oda_file_converter 下载 Windows 版并安装。
  2. 默认安装路径为 `C:\Program Files\ODA\ODAFileConverter\ODAFileConverter.exe`（本程序会自动调用）。
  3. 安装完成后，在软件中点击「从 CAD 导入 (DXF/DWG)…」，选桌面上的 `12寸更新汇总(2).dwg` 即可导入为模板。

若未安装 ODA 就选择 DWG，程序会提示下载地址。

## 从 DWG 图纸中解析 CL08JA07 参数

若您的 DWG 里含有 **CL08JA07** 的图纸（含文字与尺寸标注），可用脚本从图中**自动提取参数**（轮幅外径、PCD、中心孔、螺栓孔等）：

```bash
python extract_CL08JA07_from_dwg.py
```

默认会读取桌面上的 `12寸更新汇总(2).dwg`；也可指定路径：

```bash
python extract_CL08JA07_from_dwg.py "C:\Users\你的用户名\Desktop\你的图纸.dwg"
```

脚本会：
- 提取图中所有 **TEXT/MTEXT** 文字和 **DIMENSION** 尺寸标注；
- 根据文字中的 φ、PCD、M12、R3、C2 等关键字及标注数值推断 CL08JA07 参数；
- 将结果保存到 `CL08JA07_从DWG解析参数.json`，并更新 `hub_specs_CL08JA07_CL08JA15.py` 中的 CL08JA07 字典。

解析前请确保已安装 ezdxf；若为 DWG，还需安装 ODA File Converter。

## 文件说明

- `database.py` — 数据库表结构与增删查
- `drawing_engine.py` — 根据模板和参数绘制 PNG（含圆弧），并支持导出 DXF
- `cad_dxf.py` — DXF/DWG 读写与文字/尺寸提取
- `pdf_read.py` / `extract_pdf_drawings.py` — **PDF 图纸文字提取**（PyMuPDF）
- `PDF/` — 放置待识别的 PDF 图纸
- `wheel_drawing.py` — 钢轮轮幅正视图：参数 → PNG/DXF
- `wheel_input.sample.json` — 钢轮参数 JSON 样例（可扩展 23 项）
- `generate_wheel_from_params.py` — 命令行：JSON → 出图
- `check_environment.py` — 环境检查
- `main.py` — 图形界面：「模板出图」+「钢轮快速出图」
- `init_samples.py` — 写入示例模板
- `环境与自动出图说明.md` — 环境、尚缺资料、三种出图方式
- `drawings.db` — SQLite 数据库（运行后自动生成）
- `output/` — 默认图纸输出目录

## 扩展建议

- 在界面中增加「新建模板」表单，方便不写代码即可添加模板
- 从 DXF 导入时自动识别标注（DIMENSION）中的尺寸作为参数名
- 参数校验：在界面上根据模板的 min_value/max_value 限制输入范围
