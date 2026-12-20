<#
.SYNOPSIS
    Levanta en el Docker del Equipo 2 el n8n de desarrollo que usa el Equipo 3.
.DESCRIPTION
    Entorno separado del stack en vivo (proyecto sentinelnutri-eq3). Crea config\.env.equipo3
    si falta, carga las series 2014-2024 de prueba y muestra la direccion para el Equipo 3.
    Se puede repetir, por ejemplo cuando cambia la IP del Equipo 2.
#>
$ErrorActionPreference = "Stop"
$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$EnvFile = Join-Path $Repo "config\.env.equipo3"
$Compose = Join-Path $Repo "deploy\docker-compose.equipo3.yml"

if (-not (Test-Path $EnvFile)) { Copy-Item "$EnvFile.example" $EnvFile }

# IP de la red local: la del adaptador que tiene puerta de enlace
$Net = Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq "Up" } | Select-Object -First 1
$env:EQ3_LAN_IP = if ($Net) { @($Net.IPv4Address)[0].IPAddress } else { "localhost" }

docker compose -f $Compose --env-file $EnvFile up -d --wait
if ($LASTEXITCODE -ne 0) {
    Write-Host "No se pudo levantar el entorno. Compruebe que Docker este abierto y que exista la imagen sentinelnutri-api_engine." -ForegroundColor Red
    exit 1
}

$Api = docker compose -f $Compose --env-file $EnvFile port api_engine 8000
Invoke-RestMethod -Method Post -Uri "http://$Api/tools/extraer_fuentes" -ContentType "application/json" -Body '{"mode":"backfill"}' | Out-Null

$Port = (docker compose -f $Compose --env-file $EnvFile port n8n 5678).Split(":")[-1]
Write-Host "n8n del Equipo 3: http://$($env:EQ3_LAN_IP):$Port" -ForegroundColor Green
