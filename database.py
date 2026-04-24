# -*- coding: utf-8 -*-
"""
图纸数据库模块：存储图纸模板、参数定义与历史记录
"""
import sqlite3
import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "drawings.db")


def get_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """初始化数据库表结构"""
    conn = get_connection()
    try:
        conn.executescript("""
            -- 图纸模板表：一种可参数化的图纸类型
            CREATE TABLE IF NOT EXISTS drawing_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                shape_definition TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            );

            -- 模板参数表：该模板需要哪些参数
            CREATE TABLE IF NOT EXISTS template_parameters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                template_id INTEGER NOT NULL,
                param_name TEXT NOT NULL,
                default_value REAL NOT NULL,
                unit TEXT DEFAULT '',
                min_value REAL,
                max_value REAL,
                FOREIGN KEY (template_id) REFERENCES drawing_templates(id),
                UNIQUE(template_id, param_name)
            );

            -- 图纸记录表：每次用新参数生成的图纸记录
            CREATE TABLE IF NOT EXISTS drawing_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                template_id INTEGER NOT NULL,
                params_json TEXT NOT NULL,
                output_path TEXT,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (template_id) REFERENCES drawing_templates(id)
            );

            CREATE INDEX IF NOT EXISTS idx_records_template ON drawing_records(template_id);
            CREATE INDEX IF NOT EXISTS idx_records_created ON drawing_records(created_at);
        """)
        conn.commit()
    finally:
        conn.close()


def add_template(name: str, description: str, shape_definition: List[Dict], parameters: List[Dict]) -> int:
    """
    添加图纸模板
    :param name: 模板名称
    :param description: 说明
    :param shape_definition: 图形定义列表，每项为 {type, ...attrs}，attrs 中可用参数名
    :param parameters: 参数列表，每项为 {param_name, default_value, unit?, min_value?, max_value?}
    :return: 新模板 id
    """
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO drawing_templates (name, description, shape_definition) VALUES (?, ?, ?)",
            (name, description, json.dumps(shape_definition, ensure_ascii=False))
        )
        template_id = cur.lastrowid
        for p in parameters:
            conn.execute(
                """INSERT INTO template_parameters (template_id, param_name, default_value, unit, min_value, max_value)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (template_id, p["param_name"], p["default_value"], p.get("unit", ""),
                 p.get("min_value"), p.get("max_value"))
            )
        conn.commit()
        return template_id
    finally:
        conn.close()


def list_templates() -> List[Dict]:
    """列出所有图纸模板"""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT id, name, description, shape_definition, created_at FROM drawing_templates ORDER BY id"
        ).fetchall()
        out = []
        for r in rows:
            params = conn.execute(
                "SELECT param_name, default_value, unit, min_value, max_value FROM template_parameters WHERE template_id = ?",
                (r["id"],)
            ).fetchall()
            out.append({
                "id": r["id"],
                "name": r["name"],
                "description": r["description"] or "",
                "shape_definition": json.loads(r["shape_definition"]),
                "parameters": [
                    {"param_name": p["param_name"], "default_value": p["default_value"],
                     "unit": p["unit"] or "", "min_value": p["min_value"], "max_value": p["max_value"]}
                    for p in params
                ],
                "created_at": r["created_at"],
            })
        return out
    finally:
        conn.close()


def get_template(template_id: int) -> Optional[Dict]:
    """根据 id 获取单个模板"""
    templates = [t for t in list_templates() if t["id"] == template_id]
    return templates[0] if templates else None


def add_record(template_id: int, params: Dict[str, float], output_path: Optional[str] = None) -> int:
    """添加一次生成记录"""
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO drawing_records (template_id, params_json, output_path) VALUES (?, ?, ?)",
            (template_id, json.dumps(params, ensure_ascii=False), output_path)
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def list_records(template_id: Optional[int] = None, limit: int = 100) -> List[Dict]:
    """查询生成记录，可按模板筛选"""
    conn = get_connection()
    try:
        if template_id is not None:
            rows = conn.execute(
                """SELECT id, template_id, params_json, output_path, created_at
                   FROM drawing_records WHERE template_id = ? ORDER BY created_at DESC LIMIT ?""",
                (template_id, limit)
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT id, template_id, params_json, output_path, created_at
                   FROM drawing_records ORDER BY created_at DESC LIMIT ?""",
                (limit,)
            ).fetchall()
        return [
            {"id": r["id"], "template_id": r["template_id"], "params": json.loads(r["params_json"]),
             "output_path": r["output_path"], "created_at": r["created_at"]}
            for r in rows
        ]
    finally:
        conn.close()
