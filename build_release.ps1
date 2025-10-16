Param(
  [string]$Version = "0.1.0"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

Set-Location -Path $PSScriptRoot

$name = "POOL_Nexus_v$Version`_win.zip"
Write-Host "[INFO] Building $name" -ForegroundColor Cyan

$paths = @(
  'bot','requirements.txt','run.bat','install_and_run.ps1','README.md','USER_GUIDE_RU.md','commands_windows.txt','env.example'
)
if (Test-Path $name) { Remove-Item $name -Force }
Compress-Archive -Path $paths -DestinationPath $name -Force
Write-Host "[OK] $name created" -ForegroundColor Green


