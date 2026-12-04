# 环境引导脚本：新机器 clone 仓库后运行一次即可就绪
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host '== AI MapleStory 环境引导 =='

# 1. Python 3.11+
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue }
if (-not $py) { throw '未找到 Python。请安装 Python 3.11+ 并勾选 Add to PATH。' }
& $py.Source --version

# 2. 虚拟环境 + 依赖
if (-not (Test-Path .venv)) {
    & $py.Source -m venv .venv
    Write-Host '已创建 .venv'
}
$venvPy = Join-Path $root '.venv\Scripts\python.exe'
& $venvPy -m pip install --upgrade pip
& $venvPy -m pip install -r bot\requirements.txt

# 3. 本机私有配置（机器相关，不进 git）
if (-not (Test-Path bot\config.json)) {
    Copy-Item bot\config.example.json bot\config.json
    Write-Host '已从模板生成 bot/config.json —— 请按新机器填写窗口标题/分辨率/按键表'
}

# 4. 运行产物目录
New-Item -ItemType Directory -Force -Path logs, wz_data | Out-Null

Write-Host ''
Write-Host '== 完成 =='
Write-Host "验证: & `"$venvPy`" -m unittest discover -s tests -v"
Write-Host 'WZ 数据导入(需客户端文件):'
Write-Host '  cd tools/wz_import && npm install && node dump.mjs <客户端目录>'
Write-Host "  然后: & `"$venvPy`" tools/wz_import/import_wz.py --ndjson tools/wz_import/out/wz.ndjson"
