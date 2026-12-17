$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Get-Command python -ErrorAction Stop
if (!(Test-Path (Join-Path $root '.venv\Scripts\python.exe'))) { & $python.Source -m venv (Join-Path $root '.venv') }
& (Join-Path $root '.venv\Scripts\python.exe') -m pip install --upgrade pip
& (Join-Path $root '.venv\Scripts\python.exe') -m pip install -e "$root[dev]"
Write-Host "Zazouim installed at $root" -ForegroundColor Green
Write-Host "Run: .\start-zazouim.ps1 gui"
