# 安装 ODA File Converter（供 Python ezdxf 读取 DWG）
# 必须以「管理员身份」运行 PowerShell，再执行：
#   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
#   & "e:\自动画图\scripts\install_oda_file_converter.ps1"

$ErrorActionPreference = "Stop"
$url = "https://www.opendesign.com/guestfiles/get?filename=ODAFileConverter_QT6_vc16_amd64dll_27.1.msi"
$msi = Join-Path $env:TEMP "ODAFileConverter_QT6_vc16_amd64dll_27.1.msi"

Write-Host "Downloading ODA File Converter MSI..."
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Invoke-WebRequest -Uri $url -OutFile $msi -UseBasicParsing -TimeoutSec 600

if ((Get-Item $msi).Length -lt 1000000) {
    throw "Download failed or file too small: $msi"
}

Write-Host "Installing (silent)..."
$proc = Start-Process msiexec.exe -ArgumentList "/i `"$msi`" /qn /norestart" -Wait -PassThru
if ($proc.ExitCode -ne 0) {
    throw "msiexec failed with exit code $($proc.ExitCode). Try running this script as Administrator."
}

$exe = "C:\Program Files\ODA\ODAFileConverter\ODAFileConverter.exe"
if (Test-Path $exe) {
    Write-Host "OK: Installed at $exe"
} else {
    Write-Warning "Installer finished but exe not at default path. Search for ODAFileConverter.exe under Program Files."
}
