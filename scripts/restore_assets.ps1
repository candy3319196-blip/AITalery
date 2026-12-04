# 从 zip 恢复数据资产(多机搬运用)
# 用法: powershell -File scripts\restore_assets.ps1 <zip路径>
param(
  [Parameter(Mandatory=$true)][string]$Zip
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path $Zip)) { throw "找不到 $Zip" }
Write-Host "解包 $Zip -> $root"
Expand-Archive -Path $Zip -DestinationPath $root -Force
Write-Host "完成。验证: py -m bot.world.cli stats"
