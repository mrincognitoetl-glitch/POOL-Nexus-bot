Param(
  [string]$Repo = "",
  [string]$Version = "0.1.0",
  [string]$Token = ""
)

<#
Usage:
  ./publish_release.ps1 -Repo "owner/name" -Version "0.1.0" -Token "$env:GITHUB_TOKEN"

Requires: GitHub token with repo scope
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

if (-not $Repo) { throw 'Repo is required: owner/name' }
if (-not $Token) { throw 'Token is required: set -Token or $env:GITHUB_TOKEN' }

Set-Location -Path $PSScriptRoot
$asset = "POOL_Nexus_v$Version`_win.zip"
if (-not (Test-Path $asset)) { throw "Asset not found: $asset. Build with build_release.ps1" }

$header = @{ Authorization = "token $Token"; 'User-Agent' = 'pool-nexus-release' }

# Create release
$body = @{ tag_name = "v$Version"; name = "POOL Nexus v$Version"; body = "One-click GUI release"; draft = $false; prerelease = $false } | ConvertTo-Json
$rel = Invoke-RestMethod -Method POST -Uri "https://api.github.com/repos/$Repo/releases" -Headers $header -Body $body
$uploadUrl = $rel.upload_url.Replace('{?name,label}',"?name=$asset")

# Upload asset
$bytes = [System.IO.File]::ReadAllBytes((Resolve-Path $asset))
Invoke-RestMethod -Method POST -Uri $uploadUrl -Headers @{ Authorization = "token $Token"; 'Content-Type' = 'application/zip'; 'User-Agent'='pool-nexus-release' } -Body $bytes | Out-Null
Write-Host "[OK] Release v$Version published with asset $asset" -ForegroundColor Green


