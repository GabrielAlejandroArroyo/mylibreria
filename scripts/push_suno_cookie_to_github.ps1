# Upload SUNO_COOKIE from .env (gitignored) to GitHub Actions — never prints the cookie.
# Validates session against Clerk before uploading; captures via Chrome/Edge if missing or expired.

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot
$EnvFile = Join-Path $RepoRoot ".env"
$Repo = "GabrielAlejandroArroyo/mylibreria"
$Captura = Join-Path $RepoRoot "scripts\capturar_cookie_suno.py"

function Get-SunoCookieFromFile([string]$Path) {
    if (-not (Test-Path $Path)) { return $null }
    foreach ($line in Get-Content $Path -Encoding UTF8) {
        if ($line -match '^\s*SUNO_COOKIE\s*=\s*(.+)$') {
            return $matches[1].Trim().Trim('"').Trim("'")
        }
    }
    return $null
}

$needsCapture = $false
$cookie = Get-SunoCookieFromFile $EnvFile
if (-not $cookie -or $cookie.Length -lt 20) {
    $needsCapture = $true
} else {
    $env:SUNO_COOKIE = $cookie
    & python (Join-Path $RepoRoot "scripts\validar_suno_cookie.py") 2>$null
    if ($LASTEXITCODE -ne 0) { $needsCapture = $true }
}

if ($needsCapture) {
    Write-Host "Cookie ausente o vencida: capturando con Chrome/Edge..."
    & python $Captura --headless --timeout 180
    if ($LASTEXITCODE -ne 0) {
        & python $Captura --timeout 360
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    $cookie = Get-SunoCookieFromFile $EnvFile
}

if (-not $cookie -or $cookie.Length -lt 20) {
    Write-Host "No hay SUNO_COOKIE en .env tras la captura."
    exit 1
}

$env:SUNO_COOKIE = $cookie
$normalized = & python -c "from suno_cliente import normalize_cookie; import os; print(normalize_cookie(os.environ['SUNO_COOKIE']))"
if (-not $normalized -or $normalized.Length -lt 40) {
    Write-Host "La cookie no tiene formato __client=eyJ..."
    exit 1
}

$env:SUNO_COOKIE = $normalized
Write-Host "Comprobando sesión con Suno (Clerk)..."
& python (Join-Path $RepoRoot "scripts\validar_suno_cookie.py")
if ($LASTEXITCODE -ne 0) {
    Write-Host "La cookie no abre sesión. Repetí la captura con login en suno.com."
    exit $LASTEXITCODE
}

$normalized | gh secret set SUNO_COOKIE --repo $Repo
Write-Host "OK: secret SUNO_COOKIE actualizado en $Repo"
gh secret list --repo $Repo