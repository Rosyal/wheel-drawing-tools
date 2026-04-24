# -*- coding: utf-8 -*-
"""
主程序：图形界面
- 模板出图：数据库模板 + 参数 → PNG/DXF
- 钢轮快速出图：输入几何参数 → 轮幅正视图 PNG / DXF / **DWG**（DWG 需 ODA File Converter）
"""
import os
import sys
import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import database as db
import drawing_engine as de
import cad_dxf as cad
import wheel_drawing as wd
from wheel_formal_sheet import export_formal_wheel_sheet


def build_tab_template(app, output_dir, output_format):
    """原有：模板列表 + 参数 + 生成"""
    left = ttk.Frame(app, padding=8)
    left.pack(side=tk.LEFT, fill=tk.BOTH, expand=False)
    ttk.Label(left, text="图纸模板").pack(anchor=tk.W)
    listbox = tk.Listbox(left, height=14, width=22, font=("Microsoft YaHei UI", 10))
    listbox.pack(fill=tk.BOTH, expand=True, pady=(4, 4))
    ttk.Button(left, text="刷新列表", command=lambda: refresh_templates(listbox, right_frame)).pack(fill=tk.X)
    ttk.Button(left, text="从 CAD 导入 (DXF/DWG)…", command=lambda: do_import_dxf(listbox, right_frame)).pack(fill=tk.X, pady=(4, 0))

    right = ttk.Frame(app, padding=8)
    right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    right_frame = ttk.LabelFrame(right, text="参数与生成", padding=8)
    right_frame.pack(fill=tk.BOTH, expand=True)

    param_entries = {}
    current_template = None

    def refresh_templates(lb, rframe):
        nonlocal current_template, param_entries
        for w in rframe.winfo_children():
            w.destroy()
        param_entries.clear()
        current_template = None
        lb.delete(0, tk.END)
        templates = db.list_templates()
        for t in templates:
            lb.insert(tk.END, t["name"])
        if templates:
            lb.selection_set(0)
            on_select(0)

    def on_select(index):
        nonlocal current_template, param_entries
        for w in right_frame.winfo_children():
            w.destroy()
        param_entries.clear()
        templates = db.list_templates()
        if index < 0 or index >= len(templates):
            return
        t = templates[index]
        current_template = t
        ttk.Label(right_frame, text=t["description"] or "（无说明）", wraplength=400).pack(anchor=tk.W)
        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=6)
        for p in t["parameters"]:
            row = ttk.Frame(right_frame)
            row.pack(fill=tk.X, pady=2)
            unit = p.get("unit") or ""
            label_text = f"{p['param_name']} ({unit})："
            ttk.Label(row, text=label_text, width=18, anchor=tk.W).pack(side=tk.LEFT)
            entry = ttk.Entry(row, width=12)
            entry.insert(0, str(p["default_value"]))
            entry.pack(side=tk.LEFT, padx=4)
            param_entries[p["param_name"]] = entry
        ttk.Separator(right_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)
        ttk.Label(right_frame, text="输出格式：").pack(anchor=tk.W)
        fmt_row = ttk.Frame(right_frame)
        fmt_row.pack(fill=tk.X)
        ttk.Radiobutton(fmt_row, text="PNG", variable=output_format, value="PNG").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(fmt_row, text="DXF", variable=output_format, value="DXF").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(fmt_row, text="DWG", variable=output_format, value="DWG").pack(side=tk.LEFT)
        ttk.Label(right_frame, text="输出目录：").pack(anchor=tk.W)
        out_row = ttk.Frame(right_frame)
        out_row.pack(fill=tk.X)
        ttk.Entry(out_row, textvariable=output_dir, width=42).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        ttk.Button(out_row, text="选择…", command=lambda: output_dir.set(filedialog.askdirectory() or output_dir.get())).pack(side=tk.LEFT)
        ttk.Button(right_frame, text="生成图纸", command=do_generate).pack(pady=8)

    def do_generate():
        if current_template is None:
            messagebox.showinfo("提示", "请先选择图纸模板")
            return
        params = {}
        for name, entry in param_entries.items():
            try:
                params[name] = float(entry.get().strip())
            except ValueError:
                messagebox.showerror("错误", f"参数「{name}」请输入有效数字")
                return
        out_dir = output_dir.get().strip() or "output"
        os.makedirs(out_dir, exist_ok=True)
        fmt = output_format.get().strip().upper() or "PNG"
        base_name = f"{current_template['name']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        try:
            if fmt == "DXF":
                output_path = os.path.join(out_dir, base_name + ".dxf")
                path = cad.write_dxf(current_template["shape_definition"], params, output_path)
            elif fmt == "DWG":
                output_path = cad.write_dwg(current_template["shape_definition"], params, os.path.join(out_dir, base_name + ".dwg"))
                path = output_path
            else:
                output_path = os.path.join(out_dir, base_name + ".png")
                path = de.draw_to_file(
                    current_template["shape_definition"],
                    params,
                    output_path,
                    title=current_template["name"],
                )
            db.add_record(current_template["id"], params, path)
            messagebox.showinfo("完成", f"图纸已保存至：\n{path}")
        except Exception as e:
            messagebox.showerror("生成失败", str(e))

    def do_import_dxf(lb, rframe):
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.isdir(desktop):
            desktop = os.path.expanduser("~")
        path = filedialog.askopenfilename(
            title="选择 CAD 图纸 (DXF 或 DWG)",
            initialdir=desktop,
            filetypes=[
                ("CAD 图纸 (DWG/DXF)", "*.dwg;*.dxf"),
                ("DWG 图纸", "*.dwg"),
                ("DXF 图纸", "*.dxf"),
                ("所有文件", "*.*"),
            ],
        )
        if not path:
            return
        try:
            shapes = cad.read_cad(path)
        except Exception as e:
            messagebox.showerror("导入失败", str(e))
            return
        name = os.path.splitext(os.path.basename(path))[0]
        parameters = [{"param_name": "比例", "default_value": 1.0, "unit": "", "min_value": 0.1, "max_value": 10}]
        scaled_shapes = []
        for s in shapes:
            sc = dict(s)
            for k, v in sc.items():
                if k == "type":
                    continue
                if isinstance(v, (int, float)):
                    sc[k] = f"{v}*比例"
            scaled_shapes.append(sc)
        try:
            db.add_template(
                name=name,
                description=f"从 DXF 导入：{path}",
                shape_definition=scaled_shapes,
                parameters=parameters,
            )
            messagebox.showinfo("导入成功", f"已添加模板「{name}」，默认参数「比例=1」。")
            refresh_templates(lb, rframe)
        except Exception as e:
            messagebox.showerror("导入失败", str(e))

    listbox.bind("<<ListboxSelect>>", lambda e: on_select(listbox.curselection()[0] if listbox.curselection() else -1))
    refresh_templates(listbox, right_frame)


def build_tab_wheel(app, output_dir_wheel, wheel_fmt, wheel_sheet_mode):
    """钢轮：几何参数 → 自动出图"""
    f = ttk.Frame(app, padding=10)
    ttk.Label(
        f,
        text="输入参数后生成图纸：可选「仅轮幅正视」或「标准工程图」版面（正视 + C-C 剖视示意 + 图框 + 技术要求）。剖视与型线为参数化简图，正式投产请用企业 DWG 模板校对。扩展字段可写入 JSON，用命令行 --sheet formal。",
        wraplength=520,
    ).pack(anchor=tk.W)

    entries = {}
    rows = [
        ("型号", "CL08JA07", "str"),
        ("轮幅外径", "286", "float"),
        ("PCD", "165", "float"),
        ("中心孔直径", "115", "float"),
        ("轮毂内孔", "61", "float"),
        ("螺栓孔直径", "9.5", "float"),
        ("螺栓规格", "M12", "str"),
        ("圆角默认", "3", "float"),
        ("倒角默认", "2", "float"),
    ]
    for label, default, _ in rows:
        row = ttk.Frame(f)
        row.pack(fill=tk.X, pady=2)
        ttk.Label(row, text=label + "：", width=14, anchor=tk.W).pack(side=tk.LEFT)
        e = ttk.Entry(row, width=18)
        e.insert(0, default)
        e.pack(side=tk.LEFT)
        entries[label] = e

    row = ttk.Frame(f)
    row.pack(fill=tk.X, pady=2)
    ttk.Label(row, text="螺栓数量：", width=14, anchor=tk.W).pack(side=tk.LEFT)
    sb = tk.Spinbox(row, from_=3, to=16, width=6)
    sb.delete(0, tk.END)
    sb.insert(0, "6")
    sb.pack(side=tk.LEFT)
    entries["_spin_螺栓数量"] = sb

    ttk.Separator(f, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
    ttk.Label(f, text="输出：").pack(anchor=tk.W)
    wf = ttk.Frame(f)
    wf.pack(fill=tk.X)
    ttk.Radiobutton(wf, text="PNG", variable=wheel_fmt, value="PNG").pack(side=tk.LEFT, padx=(0, 6))
    ttk.Radiobutton(wf, text="DXF", variable=wheel_fmt, value="DXF").pack(side=tk.LEFT, padx=(0, 6))
    ttk.Radiobutton(wf, text="DWG", variable=wheel_fmt, value="DWG").pack(side=tk.LEFT, padx=(0, 6))
    ttk.Radiobutton(wf, text="全部", variable=wheel_fmt, value="ALL").pack(side=tk.LEFT)

    ttk.Separator(f, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)
    ttk.Label(f, text="图纸样式：").pack(anchor=tk.W)
    sf = ttk.Frame(f)
    sf.pack(fill=tk.X)
    ttk.Radiobutton(sf, text="仅轮幅正视", variable=wheel_sheet_mode, value="simple").pack(side=tk.LEFT, padx=(0, 10))
    ttk.Radiobutton(sf, text="标准工程图（正视+剖视+图框）", variable=wheel_sheet_mode, value="formal").pack(side=tk.LEFT)

    ttk.Label(f, text="输出目录：").pack(anchor=tk.W, pady=(6, 0))
    out_row = ttk.Frame(f)
    out_row.pack(fill=tk.X)
    ttk.Entry(out_row, textvariable=output_dir_wheel, width=48).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
    ttk.Button(out_row, text="选择…", command=lambda: output_dir_wheel.set(filedialog.askdirectory() or output_dir_wheel.get())).pack(side=tk.LEFT)

    def load_json():
        path = filedialog.askopenfilename(
            title="选择参数 JSON",
            filetypes=[("JSON", "*.json"), ("所有文件", "*.*")],
            initialdir=os.path.dirname(os.path.abspath(__file__)),
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as fp:
                data = json.load(fp)
            for k in entries:
                if k.startswith("_"):
                    continue
                if k in data and k in entries:
                    entries[k].delete(0, tk.END)
                    entries[k].insert(0, str(data[k]))
            if "螺栓数量" in data:
                entries["_spin_螺栓数量"].delete(0, tk.END)
                entries["_spin_螺栓数量"].insert(0, str(int(data["螺栓数量"])))
            messagebox.showinfo("完成", "已从 JSON 载入参数")
        except Exception as e:
            messagebox.showerror("失败", str(e))

    def do_wheel():
        try:
            params = {
                "型号": entries["型号"].get().strip(),
                "轮幅外径": float(entries["轮幅外径"].get()),
                "PCD": float(entries["PCD"].get()),
                "中心孔直径": float(entries["中心孔直径"].get()),
                "轮毂内孔": float(entries["轮毂内孔"].get()),
                "螺栓孔直径": float(entries["螺栓孔直径"].get()),
                "螺栓数量": int(float(entries["_spin_螺栓数量"].get())),
                "螺栓规格": entries["螺栓规格"].get().strip() or "M12",
                "圆角默认": float(entries["圆角默认"].get()),
                "倒角默认": float(entries["倒角默认"].get()),
            }
        except ValueError as e:
            messagebox.showerror("错误", f"请检查数字字段：{e}")
            return
        out_dir = output_dir_wheel.get().strip() or "output"
        os.makedirs(out_dir, exist_ok=True)
        base = f"{params['型号']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}".replace("/", "-")
        fmt = wheel_fmt.get()
        png = fmt in ("PNG", "ALL")
        dxf = fmt in ("DXF", "ALL")
        dwg = fmt in ("DWG", "ALL")
        try:
            if wheel_sheet_mode.get() == "formal":
                full = dict(params)
                full.setdefault("产品名称", str(full.get("型号", "钢制车轮")) + " 钢制车轮")
                full.setdefault("图号", full.get("型号", ""))
                full.setdefault("规格型号", "")
                png_path, dxf_path, dwg_path = export_formal_wheel_sheet(
                    full, out_dir, base, png=png, dxf=dxf, dwg=dwg
                )
            else:
                png_path, dxf_path, dwg_path = wd.export_wheel(
                    params, out_dir, base, png=png, dxf=dxf, dwg=dwg
                )
            meta = os.path.join(out_dir, base + "_params.json")
            with open(meta, "w", encoding="utf-8") as fp:
                json.dump(params, fp, ensure_ascii=False, indent=2)
            msg = []
            if png_path:
                msg.append("PNG: " + png_path)
            if dxf_path:
                msg.append("DXF: " + dxf_path)
            if dwg_path:
                msg.append("DWG: " + dwg_path)
            msg.append("参数: " + meta)
            messagebox.showinfo("完成", "\n".join(msg))
        except Exception as e:
            messagebox.showerror("生成失败", str(e))

    btn_row = ttk.Frame(f)
    btn_row.pack(fill=tk.X, pady=12)
    ttk.Button(btn_row, text="生成轮幅正视图", command=do_wheel).pack(side=tk.LEFT, padx=(0, 8))
    ttk.Button(btn_row, text="从 JSON 载入…", command=load_json).pack(side=tk.LEFT)

    return f


def main():
    db.init_db()
    app = tk.Tk()
    app.title("参数化图纸 - 自动绘图")
    app.geometry("780x620")
    app.minsize(640, 500)

    root_dir = os.path.dirname(os.path.abspath(__file__))
    output_dir = tk.StringVar(value=os.path.join(root_dir, "output"))
    output_format = tk.StringVar(value="PNG")
    output_dir_wheel = tk.StringVar(value=os.path.join(root_dir, "output"))
    wheel_fmt = tk.StringVar(value="DWG")
    wheel_sheet_mode = tk.StringVar(value="formal")

    nb = ttk.Notebook(app, padding=4)
    nb.pack(fill=tk.BOTH, expand=True)

    tab1 = ttk.Frame(nb)
    tab2 = ttk.Frame(nb)
    nb.add(tab1, text="模板出图")
    nb.add(tab2, text="钢轮快速出图")

    build_tab_template(tab1, output_dir, output_format)
    build_tab_wheel(tab2, output_dir_wheel, wheel_fmt, wheel_sheet_mode)

    app.mainloop()


if __name__ == "__main__":
    main()
