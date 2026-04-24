# -*- coding: utf-8 -*-
"""项目路径常量（总图 DWG 母版目录等）。"""
import os

ROOT = os.path.dirname(os.path.abspath(__file__))

# 用户总图 / 模板 DWG 存放目录（与 README 中说明一致时可修改）
DWG_TEMPLATE_DIR = os.path.join(ROOT, "DWG")
