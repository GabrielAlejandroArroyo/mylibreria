# Upload SUNO_COOKIE from .env (gitignored) to GitHub Actions — never prints the cookie.
# Usage: copy __client from suno.com into .env, then: .\scripts\push_suno_cookie_to_github.ps1

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $RepoRoot ".env"
$Repo = "GabrielAlejandroArroyo/mylibreria"

function Get-SunoCookieFromFile([string]$Path) {
    if (-not (Test-Path $Path)) { return $null }
    foreach ($line in Get-Content $Path -Encoding UTF8) {
        if ($line -match '^\s*SUNO_COOKIE\s*=\s*(.+)$') {
            return $matches[1].Trim().Trim('"').Trim("'")
        }
    }
    return $null
}

$cookie = Get-SunoCookieFromFile $EnvFile
if (-not $cookie) {
    $cookie = Get-SunoCookieFromFile (Join-Path $RepoRoot ".env.local")
}
if (-not $cookie) {
    $clip = (Get-Clipboard -Raw) -replace '[\r\n]+', ''
    if ($clip -and ($clip -match '__client' -or $clip -match 'Bearer')) {
        $cookie = $clip.Trim()
    }
}

if (-not $cookie -or $cookie.Length -lt 20) {
    Write-Host @"
No encontré SUNO_COOKIE.

1) En suno.com (logueado): F12 → Application → Cookies → copiá __client
2) Creá o editá .env en la raíz del repo con una línea:
   SUNO_COOKIE=__client=TU_VALOR
   (o dejá copiado en el portapapeles y volvé a correr este script)

Luego:
   .\scripts\push_suno_cookie_to_github.ps1
"@
    exit 1
}

$cookie | gh secret set SUNO_COOKIE --repo $Repo
Write-Host "OK: secret SUNO_COOKIE actualizado en $Repo"
gh secret list --repo $Repo