$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Error "Docker was not found on PATH. Install/start Docker Desktop, then open a NEW PowerShell and run: docker version"
    exit 1
}

Write-Host "=== ops-compose-lab: down ==="
docker compose down --remove-orphans
