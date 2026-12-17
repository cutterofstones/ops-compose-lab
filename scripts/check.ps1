$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
Write-Host "=== ops-compose-lab: check ==="
python tools/check_health.py @args
exit $LASTEXITCODE
