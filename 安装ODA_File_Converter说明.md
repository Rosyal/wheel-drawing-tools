# 安装 ODA File Converter（读 DWG 必需）

这不是 pip 包，而是 **Open Design Alliance** 提供的 **Windows 安装程序**（MSI）。Python 的 `ezdxf` 通过调用本机上的 `ODAFileConverter.exe` 才能把 **DWG** 转成临时 DXF 再读取。

---

## 方式一：官网下载后双击安装（推荐）

1. 打开：<https://www.opendesign.com/guestfiles/oda_file_converter>
2. 在 **Windows** 一行点击 **Download**（文件名类似 `ODAFileConverter_QT6_vc16_amd64dll_27.1.msi`）。
3. 双击 MSI，按向导安装（默认路径一般为）：
   - `C:\Program Files\ODA\ODAFileConverter\ODAFileConverter.exe`

---

## 方式二：用本仓库脚本（需管理员 PowerShell）

若已下载好 MSI，或让脚本自动下载并静默安装：

1. 右键 **PowerShell** → **以管理员身份运行**。
2. 执行（路径按你本机项目目录修改）：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
cd "e:\自动画图"
.\scripts\install_oda_file_converter.ps1
```

---

## 安装后自检

在已安装 `ezdxf` 的环境中执行：

```python
from ezdxf.addons import odafc
print(odafc.is_installed())  # 应为 True
```

若为 `False`，在 `ezdxf` 配置里指定 `win_exec_path`（见 [ezdxf odafc 文档](https://ezdxf.readthedocs.io/en/stable/addons/odafc.html)）。

---

## 与本项目的关系

- 读 **DXF**：不需要 ODA，只需 `pip install ezdxf`。
- 读 **DWG**：必须安装 ODA File Converter，并保证 `ODAFileConverter.exe` 可被找到。

---

## 说明

本机若无法自动静默安装，多半是 **未以管理员身份运行 MSI**。请用方式一在资源管理器中双击安装即可。
