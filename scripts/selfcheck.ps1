# AI MapleStory 一键环境自检与修复(新机器首次运行)
# 用法: powershell -ExecutionPolicy Bypass -File scripts\selfcheck.ps1
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$fail = 0

function Check($name, $ok, $hint) {
  if ($ok) { Write-Host "[OK] $name" -ForegroundColor Green }
  else {
    Write-Host "[!!] $name" -ForegroundColor Red
    if ($hint) { Write-Host "     -> $hint" -ForegroundColor Yellow }
    $script:fail++
  }
}

Write-Host "== AI MapleStory 环境自检 ==" -ForegroundColor Cyan
Write-Host "工作区: $root"

# 1. git
$git = Get-Command git -ErrorAction SilentlyContinue
Check "git" ($null -ne $git) "安装 Git for Windows: https://git-scm.com/download/win"

# 2. Python 3.11+
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue }
$pyPath = ""
if ($py) { $pyPath = $py.Source }
if (-not $pyPath -and (Test-Path "$root\.venv\Scripts\python.exe")) { $pyPath = "$root\.venv\Scripts\python.exe" }
$pyVer = ""
if ($pyPath) { $pyVer = (& $pyPath --version 2>&1 | Out-String).Trim() }
Check "Python 3.11+ ($pyVer)" ($pyPath -and $pyVer -match '3\.(1[1-9])') `
  "安装 Python 3.11+: https://www.python.org/downloads/ 并勾选 Add to PATH"

# 3. pip 依赖(缺失自动安装, 直连失败换清华镜像)
if ($pyPath) {
  $neededBot = @("mss", "cv2", "numpy", "PIL", "pydirectinput", "yaml")
  $neededWeb = @("fastapi", "uvicorn", "jinja2", "multipart", "httpx")
  $missing = @()
  foreach ($m in ($neededBot + $neededWeb)) {
    & $pyPath -c "import $m" 2>$null
    if ($LASTEXITCODE -ne 0) { $missing += $m }
  }
  if ($missing.Count -gt 0) {
    Write-Host "[..] 缺少依赖: $($missing -join ', '), 正在安装..." -ForegroundColor Yellow
    & $pyPath -m pip install -q -r bot\requirements.txt -r web\requirements.txt 2>$null
    if ($LASTEXITCODE -ne 0) {
      & $pyPath -m pip install -q -i https://pypi.tuna.tsinghua.edu.cn/simple -r bot\requirements.txt -r web\requirements.txt
    }
    $still = @()
    foreach ($m in ($neededBot + $neededWeb)) {
      & $pyPath -c "import $m" 2>$null
      if ($LASTEXITCODE -ne 0) { $still += $m }
    }
    Check "pip 依赖(bot+web)" ($still.Count -eq 0) "仍未装上的: $($still -join ', ') —— 手动 pip install 或检查网络"
  } else {
    Check "pip 依赖(bot+web)" $true ""
  }
} else {
  Check "pip 依赖(bot+web)" $false "先修好 Python"
}

# 4. 可选环境(只报告, 不安装)
$node = Get-Command node -ErrorAction SilentlyContinue
if ($node) {
  $nodeVer = (& $node.Source --version 2>&1 | Out-String).Trim()
  Write-Host "[i ] Node.js: 有($nodeVer)" -ForegroundColor DarkGray
} else {
  Write-Host "[i ] Node.js: 无 —— 仅客户端WZ解包备用需要, 非必需" -ForegroundColor DarkGray
}
$dotnet = Get-Command dotnet -ErrorAction SilentlyContinue
if ($dotnet) {
  $dnVer = (& $dotnet.Source --version 2>&1 | Out-String).Trim()
  Write-Host "[i ] .NET SDK: 有($dnVer)" -ForegroundColor DarkGray
} else {
  Write-Host "[i ] .NET SDK: 无 —— 仅WZ解析备选方案需要, 非必需" -ForegroundColor DarkGray
}

# 5. 数据资产
$sqlite = "$root\wz_data\maple.sqlite"
if (Test-Path $sqlite) {
  $mb = [math]::Round((Get-Item $sqlite).Length / 1MB, 1)
  Check "知识库数据库 ($mb MB)" $true ""
} else {
  Check "知识库数据库" $false "两种恢复方式: ① powershell -File scripts\restore_assets.ps1 <网盘zip> ② 重跑 scripts 见 docs/开发环境.md 第5节"
}
foreach ($d in @("minimaps", "renders", "mobs")) {
  $n = 0
  if (Test-Path "$root\assets\$d") { $n = (Get-ChildItem "$root\assets\$d" -File | Measure-Object).Count }
  Check "assets\$d ($n 个文件)" ($n -gt 0) "随网盘 zip 恢复"
}

# 6. 单元测试
if ($pyPath) {
  & $pyPath -m unittest discover -s tests 2>&1 | Out-Null
  Check "bot 单元测试(全部)" ($LASTEXITCODE -eq 0) "看上方测试输出定位失败项"
  & $pyPath -m unittest discover -s tests -p test_web.py 2>&1 | Out-Null
  Check "Web 控制台冒烟测试" ($LASTEXITCODE -eq 0) "缺少 fastapi 环境时先修 pip 依赖"
} else {
  Check "单元测试" $false "需要 Python"
}

# 7. git 仓库状态
if ($git) {
  $dirty = git -C $root status --porcelain 2>$null
  Check "git 工作区干净" ([string]::IsNullOrWhiteSpace($dirty)) "有未提交变更: 检查 git status"
}

Write-Host ""
if ($fail -eq 0) {
  Write-Host "== 全部通过 ✅ ==" -ForegroundColor Green
  Write-Host "下一步:" -ForegroundColor Cyan
  Write-Host "  1. 恢复数据资产(若第5节有缺失): powershell -File scripts\restore_assets.ps1 <网盘zip路径>"
  Write-Host "  2. 改 Web 控制台密码: 编辑 web\config.json (password/secret)"
  Write-Host "  3. 启动控制台: py -m web.app  (浏览器开 http://本机IP:8800)"
  Write-Host "  4. 配置 Tailscale(云端远程访问), 见 docs/云端部署与Web控制台.md"
  Write-Host "  5. 在 DSH 会话告诉我'已到家并自检通过', 继续后续工作计划(见 docs/进度快照.md)"
} else {
  Write-Host "== 有 $fail 项未通过 ❌ ==" -ForegroundColor Red
  Write-Host "按上面 -> 提示逐项修复后重跑本脚本。"
}
exit $fail
