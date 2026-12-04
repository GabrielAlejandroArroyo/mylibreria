# Cookie Suno + secret GitHub + sync local (un comando).
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

Write-Host "Renovando cookie Suno si hace falta y subiendo secret a GitHub..."
Write-Host "Se abre Chrome/Edge aparte (perfil mylibreria). NO lo cierres: logueate con Gmail (hasta 10 min)."
& python (Join-Path $RepoRoot "scripts\capturar_cookie_suno.py") --subir-github --timeout 600
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Sincronizando biblioteca (archivos del catálogo no ensucian git status)..."
$env:SUNO_SUBIR_GITHUB = "0"
& python (Join-Path $RepoRoot "scripts\git_catalog_local.py")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& python (Join-Path $RepoRoot "sincronizar.py") --publicar-web --auto-cookie
exit $LASTEXITCODE