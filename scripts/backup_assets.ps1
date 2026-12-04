# 打包数据资产到 dist/ 目录(多机搬运用, 上传网盘)
# 用法: powershell -File scripts\backup_assets.ps1
param(
  [string]$Target = ""
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
if (-not $Target) { $Target = Join-Path $root "dist" }

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$out = Join-Path $Target "ai-maple-assets-$stamp.zip"
New-Item -ItemType Directory -Force -Path $Target | Out-Null

# 收集存在的资产(assets 目录 + sqlite + 断点文件)
$items = @("assets")
foreach ($f in @("wz_data\maple.sqlite", "wz_data\skip_404.txt", "wz_data\skip_404_mobs.txt")) {
  if (Test-Path (Join-Path $root $f)) { $items += $f }
}

Write-Host "打包中 -> $out"
# 只打包资产与数据库, 不含代码(代码走 git)
Compress-Archive -Path ($items | ForEach-Object { Join-Path $root $_ }) -DestinationPath $out -Force

$size = [math]::Round((Get-Item $out).Length / 1MB, 1)
Write-Host "完成: $out ($size MB)"
Write-Host "迁移到新机器后运行: powershell -File scripts\restore_assets.ps1 <zip路径>"
