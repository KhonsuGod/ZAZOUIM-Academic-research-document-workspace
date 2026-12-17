param([Parameter(Position=0)][string]$Command = 'gui')
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $root '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Zazouim is not installed. Run .\install.ps1 first.' }
& $python -m zazouim $Command @args
