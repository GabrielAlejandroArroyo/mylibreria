# Vercel — primera configuración (M5)

Publicación **solo** vía GitHub Actions (`.github/workflows/deploy.yml`). La integración Git de Vercel queda desactivada (`vercel.json` → `git.deploymentEnabled: false`).

## 1. Proyecto en Vercel (una vez)

1. [vercel.com](https://vercel.com) → **Continue with GitHub**.
2. Plan **Hobby** (uso personal).
3. **No** conectar deploy automático del repo; el deploy lo hace Actions.

Creá el proyecto (nombre sugerido `mylibreria`):

```powershell
npx --yes vercel@latest project add mylibreria --token <VERCEL_TOKEN>
npx --yes vercel@latest link --yes --project mylibreria --token <VERCEL_TOKEN>
npx --yes vercel@latest git disconnect --yes --token <VERCEL_TOKEN>
```

Copiá `orgId` y `projectId` de `.vercel/project.json` (nunca al repo; `.vercel` está en `.gitignore`).

## 2. Secrets en GitHub

Repo → **Settings → Secrets and variables → Actions**:

| Secret | Valor |
|--------|--------|
| `VERCEL_TOKEN` | Token en [vercel.com/account/tokens](https://vercel.com/account/tokens) |
| `VERCEL_ORG_ID` | De `.vercel/project.json` |
| `VERCEL_PROJECT_ID` | De `.vercel/project.json` |
| `NEXT_PUBLIC_SUPABASE_URL` | Opcional: URL Supabase cloud o vacío hasta tener proyecto |
| `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Opcional: publishable key |

```powershell
gh secret set VERCEL_TOKEN --repo GabrielAlejandroArroyo/mylibreria
gh secret set VERCEL_ORG_ID --repo GabrielAlejandroArroyo/mylibreria
gh secret set VERCEL_PROJECT_ID --repo GabrielAlejandroArroyo/mylibreria
```

## 3. Variables en Vercel (producción)

Para que **Actualizar biblioteca** sincronice Suno desde la web (sin cookie en el navegador):

| Variable | Valor |
|----------|--------|
| `GITHUB_SYNC_DISPATCH_TOKEN` | PAT con **Actions: read and write** y **Secrets: read and write** en este repo |
| `SUNO_COOKIE_UPLOAD_PIN` | Opcional: clave que pedís en la UI al subir cookie (si no querés endpoint abierto) |

```powershell
npx vercel env add GITHUB_SYNC_DISPATCH_TOKEN production --token <VERCEL_TOKEN>
```

GitHub Actions sigue necesitando **`SUNO_COOKIE`** para el sync real (ver `docs/runbook.md`).

Si usás Supabase en la nube para el front:

```powershell
npx vercel env add NEXT_PUBLIC_SUPABASE_URL production --token <VERCEL_TOKEN>
npx vercel env add NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY production --token <VERCEL_TOKEN>
```

## 4. Primer deploy

Integrá un cambio a `main` o ejecutá **Actions → Deploy → Run workflow**.

## 5. Verificar (#39)

```powershell
curl -s -o $null -w "%{http_code}" https://mylibreria.vercel.app
```

Debe responder **200**. Actualizá `swf.json` → `app_url` si el dominio `.vercel.app` es otro.

Si más adelante hay auth en Supabase: **Site URL** = tu dominio Vercel.