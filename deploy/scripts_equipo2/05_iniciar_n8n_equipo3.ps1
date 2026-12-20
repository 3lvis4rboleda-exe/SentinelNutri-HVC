<#
.SYNOPSIS
    Levanta en el Docker del Equipo 2 el n8n de desarrollo que usa el Equipo 3.
.DESCRIPTION
    Entorno separado del stack en vivo (proyecto sentinelnutri-eq3). Crea config\.env.equipo3
    si falta, carga las series 2014-2024 de prueba y abre un tunel HTTPS de Cloudflare.
    Se puede repetir: hacerlo si se reinicio el tunel, porque la direccion cambia.
#>
$ErrorActionPreference = "Stop"
$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$EnvFile = Join-Path $Repo "config\.env.equipo3"
$Compose = Join-Path $Repo "deploy\docker-compose.equipo3.yml"

if (-not (Test-Path $EnvFile)) { Copy-Item "$EnvFile.example" $EnvFile }

# Conserva la URL publica si el tunel ya esta activo
function Get-TunnelUrl {
    $Old = $ErrorActionPreference; $ErrorActionPreference = "Continue"
    $Log = cmd /c "docker logs sentinelnutri_eq3_tunnel 2>&1" | Out-String
    $ErrorActionPreference = $Old
    $Found = [regex]::Matches($Log, "https://[a-z0-9]+(-[a-z0-9]+)+\.trycloudflare\.com")
    if ($Found.Count) { $Found[$Found.Count - 1].Value }
}
$Url = Get-TunnelUrl
if ($Url) { $env:EQ3_PUBLIC_URL = "$Url/" }

docker compose -f $Compose --env-file $EnvFile up -d --wait
if ($LASTEXITCODE -ne 0) {
    Write-Host "No se pudo levantar el entorno. Compruebe que Docker este abierto y que exista la imagen sentinelnutri-api_engine." -ForegroundColor Red
    exit 1
}

$Api = docker compose -f $Compose --env-file $EnvFile port api_engine 8000
Invoke-RestMethod -Method Post -Uri "http://$Api/tools/extraer_fuentes" -ContentType "application/json" -Body '{"mode":"backfill"}' | Out-Null

$Port = (docker compose -f $Compose --env-file $EnvFile port n8n 5678).Split(":")[-1]
# n8n se declara sano antes de publicar sus rutas: reintentar
$Settings = $null
for ($i = 0; $i -lt 30 -and -not $Settings; $i++) {
    try { $Settings = Invoke-RestMethod "http://localhost:$Port/rest/settings" } catch { Start-Sleep 2 }
}
if ($Settings.data.userManagement.showSetupOnFirstLoad -ne $false) {
    Write-Host "Cree primero la cuenta en http://localhost:$Port y repita el script: sin propietario no se publica." -ForegroundColor Yellow
    exit 0
}

docker compose -f $Compose --env-file $EnvFile --profile publico up -d --no-recreate tunnel
for ($i = 0; $i -lt 30; $i++) { $Url = Get-TunnelUrl; if ($Url) { break }; Start-Sleep 2 }
if (-not $Url) { Write-Host "El tunel no entrego una direccion. Revise: docker logs sentinelnutri_eq3_tunnel" -ForegroundColor Red; exit 1 }

if ($env:EQ3_PUBLIC_URL -ne "$Url/") {
    $env:EQ3_PUBLIC_URL = "$Url/"
    docker compose -f $Compose --env-file $EnvFile up -d --wait n8n
}
Write-Host "n8n del Equipo 3: $Url" -ForegroundColor Green
