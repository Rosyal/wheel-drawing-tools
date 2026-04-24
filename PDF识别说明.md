# PDF 图纸识别说明

## 功能

- 从 **`PDF/`** 文件夹（或你指定的目录）读取 **`.pdf` 图纸**。
- 使用 **PyMuPDF** 提取：
  - 全文、**按页文本**
  - **词级坐标**（第一页导出为 `*_page1_words.json`，便于定位尺寸与标注）
  - **文本块**（可选，见 `pdf_read.extract_blocks`）
- 粗提取 **钢轮相关线索**（φ 尺寸、PCD、M12、型号如 CL08JA07），结果写入 `keyword_hints`。

## 安装

```bash
pip install pymupdf
```

或：`pip install -r requirements.txt`

## 使用方法

1. 把你的 PDF 图纸放入项目下的 **`PDF/`** 目录。
2. 运行：

```bash
python extract_pdf_drawings.py
```

或指定目录 / 单文件：

```bash
python extract_pdf_drawings.py "E:\自动画图\PDF"
python extract_pdf_drawings.py --file "E:\自动画图\PDF\某图.pdf"
```

3. 结果默认在 **`output/pdf_extracted/`**：
   - `图纸名_extracted.json`：每页文字、全文预览、keyword_hints
   - `图纸名_page1_words.json`：第一页词与坐标

## 代码调用示例

```python
import pdf_read as pr
text = pr.extract_text_full(r"PDF\我的图.pdf")
pages = pr.extract_pages(r"PDF\我的图.pdf")
words = pr.extract_words(r"PDF\我的图.pdf", page_index=0)
```

## 限制

| 情况 | 说明 |
|------|------|
| **矢量/文字层 PDF** | 可较好提取文字与坐标 |
| **纯扫描图片 PDF** | 无文字层时提取为空，需 **OCR**（如 Tesseract + 图像预处理），当前版本未内置 |
| **几何还原为 DXF** | 不自动矢量化；若需 CAD 几何，请使用 **DWG/DXF** 流程或导出矢量 PDF 后再专项处理 |

## 与钢轮 23 项参数

识别出的文字可人工或脚本映射到 **`识图参数确认清单.md`** 中的 23 项；需要时可扩展 `infer_keywords_from_text` 或单独写规则匹配。
