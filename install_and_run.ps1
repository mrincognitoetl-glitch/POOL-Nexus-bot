Param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Write-Info($msg) { Write-Host "[INFO] $msg" -ForegroundColor Cyan }
function Write-Ok($msg) { Write-Host "[OK]   $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "[WARN] $msg" -ForegroundColor Yellow }
function Test-Command($name) { try { $null = Get-Command $name -ErrorAction Stop; return $true } catch { return $false } }

# Ensure TLS
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

Set-Location -Path $PSScriptRoot

Write-Info "Checking Python availability"
$pythonOk = (Test-Command 'py') -or (Test-Command 'python')
if (-not $pythonOk) {
  Write-Info "Python not found. Downloading Python 3.10 installer..."
  $pythonUrl = 'https://www.python.org/ftp/python/3.10.11/python-3.10.11-amd64.exe'
  $installer = Join-Path $env:TEMP 'python-3.10.11-amd64.exe'
  Invoke-WebRequest -Uri $pythonUrl -OutFile $installer -UseBasicParsing
  Write-Info "Installing Python (current user only)"
  $args = @('/quiet','InstallAllUsers=0','PrependPath=1','Include_pip=1','SimpleInstall=1')
  Start-Process -FilePath $installer -ArgumentList $args -Wait -NoNewWindow
  Remove-Item $installer -ErrorAction SilentlyContinue
}

# Re-check
$pyCmd = if (Test-Command 'py') { 'py -3' } elseif (Test-Command 'python') { 'python' } else { $null }
if (-not $pyCmd) { throw 'Python installation failed' }
Write-Ok "Python is ready"

Write-Info "Creating and activating virtual environment (.venv)"
if (-not (Test-Path .venv)) {
  if ($pyCmd -like 'py*') { & py -3 -m venv .venv } else { & python -m venv .venv }
}
$activate = Join-Path (Resolve-Path .venv).Path 'Scripts\Activate.ps1'
if (-not (Test-Path $activate)) { throw 'Failed to create virtual environment' }
. $activate
Write-Ok ".venv activated"

Write-Info "Upgrading pip and installing dependencies"
python -m pip install --upgrade pip
pip install -r requirements.txt
Write-Ok "Dependencies installed"

Write-Info "Preparing .env"
if (-not (Test-Path .env)) {
  if (Test-Path env.example) { Copy-Item env.example .env }
  else { New-Item -ItemType File -Path .env | Out-Null }
}
Write-Ok ".env prepared"

Write-Info "Starting GUI"
python -m bot.gui.app


