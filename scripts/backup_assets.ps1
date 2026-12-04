# 打包数据资产到指定位置(多机搬运用)
# 用法: powershell -File scripts\backup_assets.ps1 [目标目录]   (默认 E:\ai-maple-assets)
param(
  [string]$Target = "E:\ai-maple-assets"
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$out = Join-Path $Target "ai-maple-assets-$stamp.zip"
New-Item -ItemType Directory -Force -Path $Target | Out-Null

Write-Host "打包中 -> $out"
# 只打包资产与数据库, 不含代码(代码走 git)
Compress-Archive -Path assets, wz_data\maple.sqlite -DestinationPath $out -Force

$size = [math]::Round((Get-Item $out).Length / 1MB, 1)
Write-Host "完成: $out ($size MB)"
Write-Host "迁移到新机器后运行: powershell -File scripts\restore_assets.ps1 <zip路径>"
