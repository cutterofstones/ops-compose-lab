$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
Write-Host "=== ops-compose-lab: down ==="
docker compose down --remove-orphans
