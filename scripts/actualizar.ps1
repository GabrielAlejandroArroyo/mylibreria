# Cookie Suno + secret GitHub + sync local (un comando).
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

Write-Host "Renovando cookie Suno si hace falta y subiendo secret a GitHub..."
& python (Join-Path $RepoRoot "scripts\capturar_cookie_suno.py") --headless --subir-github --timeout 300
if ($LASTEXITCODE -ne 0) {
    Write-Host "Captura automática falló; intentá de nuevo con ventana visible (sin --headless)."
    & python (Join-Path $RepoRoot "scripts\capturar_cookie_suno.py") --subir-github --timeout 360
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "Sincronizando biblioteca..."
$env:SUNO_SUBIR_GITHUB = "0"
& python (Join-Path $RepoRoot "sincronizar.py") --publicar-web --auto-cookie
exit $LASTEXITCODE