# Runbook — Mi Librería

## Entornos

| Entorno | Qué sirve | Sync Suno |
|---------|-----------|-----------|
| Local `127.0.0.1:8765` | FastAPI + `web/` | Sí, vía API `/api/sincronizar` o `sincronizar.py` con `SUNO_COOKIE` en `.env` |
| Vercel | `docs/` + funciones `api/` | Sí vía botón → `api/sync-trigger` → workflow Actions (sin cookie en el navegador) |
| GitHub Pages | `docs/` en `main` (transición) | No directo; ver [transicion-pages-vercel.md](infra/transicion-pages-vercel.md) |

## Deploy Vercel (Actions)

Workflow **Deploy** en cada push a `main`. Requiere secrets: `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`; opcional `NEXT_PUBLIC_SUPABASE_*` para el build.

Pasos iniciales: [infra/vercel-setup.md](infra/vercel-setup.md). Sin secrets, el job falla hasta configurarlos (esperado).

## GitHub Actions — workflow «Sincronizar Suno»

1. Siempre corre `python generar_sitio.py` y puede commitear `docs/` y catálogos.
2. **Sin** secret `SUNO_COOKIE`: no llama a `sincronizar.py`; publica lo que ya está en el repo. El log muestra un warning.
3. **Con** `SUNO_COOKIE` (y opcional `OPENAI_API_KEY`): corre `sincronizar.py --publicar-web`, actualiza catálogos y karaoke si aplica, luego commitea y pushea si hay cambios.

### Configurar secret

Repo → Settings → Secrets and variables → Actions → New repository secret → `SUNO_COOKIE`.

**Desde Windows (recomendado):** conexión automática con Chrome/Edge y perfil dedicado en `%LOCALAPPDATA%\mylibreria\suno-profile` (fuera del repo). Iniciás sesión en suno.com con Gmail **una vez**; el sistema lee `__client` por CDP local, guarda `.env` (gitignored) y puede subir el secret.

```powershell
.\scripts\actualizar.ps1
```

Un solo comando: renueva cookie si venció, sube `SUNO_COOKIE` a GitHub y corre `sincronizar.py --publicar-web`.

Alternativas:

```powershell
python scripts/capturar_cookie_suno.py --subir-github
.\scripts\push_suno_cookie_to_github.ps1
```

En **Vercel**: **Conectar Suno** → pegá `__client` de **auth.suno.com** → **Subir sesión y sincronizar** (`POST /api/suno-cookie`). El PAT de Vercel necesita `secrets:write`.

En la UI local (`http://127.0.0.1:8765`): **Conectar automáticamente** o pegar cookie (`POST /api/sesion`).

Los scripts **no imprimen** la cookie. En CI no se abre ningún navegador (`captura automática deshabilitada en CI`).

La cookie caduca: si el log dice *cookie expiró*, repetí el script con cookie nueva y volvé a disparar **Sincronizar Suno** (web, Actions o `POST /api/sync-trigger` en Vercel). El script **valida la sesión** con Clerk antes de subir; en CI corre `scripts/validar_suno_cookie.py` antes de `sincronizar.py`.

### Verificar sync exitoso

- Actions: job en verde; commit «Publicar sitio y actualizar biblioteca» si hubo cambios.
- Revisar `sync_estado.json` y cantidad de temas en `catalogo.json` / `docs/temas.json`.
- Con `SUNO_COOKIE` configurado, el job corre `scripts/validar_sync_estado.py` después de `sincronizar.py` (comprueba `ultima_sync` ISO). Si el sync falla, **no** llega al paso Publicar (no se commitea estado a medias).
- **Ejecución manual:** Actions → Sincronizar Suno → Run workflow. Desactivá `skip_sync` para traer temas de Suno; activalo para solo regenerar `docs/` sin API.

### Commit opcional tras sync

Si no hay cambios en catálogo ni sitio, el paso Publicar no crea commit (comportamiento esperado). Si hubo sync con temas nuevos, revisá que `sync_estado.json` incluya `ultima_sync` actualizado en el commit.

## Actualizar biblioteca en Vercel

1. En **Vercel** → proyecto → Settings → Environment Variables → **`GITHUB_SYNC_DISPATCH_TOKEN`**: PAT fine-grained (o classic) del repo con permiso **Actions: read and write** (y acceso al repo `mylibreria`). Solo en servidor; nunca en el front.
2. En **GitHub Actions** debe seguir existiendo **`SUNO_COOKIE`** para que el workflow traiga temas de Suno.
3. El usuario toca **Actualizar biblioteca** → `POST /api/sync-trigger` → workflow **Sincronizar Suno** → la UI hace polling hasta que termina → recarga `temas.json`.

Sin `GITHUB_SYNC_DISPATCH_TOKEN`, el botón vuelve al comportamiento anterior: solo recarga el catálogo publicado y lo indica en el mensaje de estado.

## Qué ve el usuario en Pages sin cookie nueva

- La web sigue funcionando con el catálogo ya publicado.
- En GitHub Pages (si aún se usa) no hay `api/`; ahí «Actualizar» solo recarga `temas.json`. En Vercel aplica la sección anterior.

## Qué ve el usuario en local

- Sync requiere servidor en el puerto **8765**.
- Con `sincronizar.py` en terminal interactiva, `--auto-cookie` está activo: renueva cookie antes de fallar.
- Sin cookie y sin auto-capture (CI o `--no-auto-cookie`), error explícito `Falta SUNO_COOKIE`.

## Fallos frecuentes

| Síntoma | Acción |
|---------|--------|
| Sync local falla al instante | Revisar `.env` y renovar cookie Suno |
| Pages desactualizada respecto a la cuenta | Renovar `SUNO_COOKIE` (`push_suno_cookie_to_github.ps1`) y disparar workflow |
| Actions: *cookie expiró o no hay sesión* | En tu PC: `.\scripts\actualizar.ps1` o `push_suno_cookie_to_github.ps1`; luego re-disparar el workflow |
| Karaoke sin línea activa | Falta timing en `docs/karaoke_timings.json`; opcional regenerar con scripts de karaoke |
| Letra desfasada del audio | Ver [karaoke-sync-audit.md](karaoke-sync-audit.md): en Vercel suele ser embed + lead fijo; en local suele ir con `audio.currentTime` |
| Faltan timings en `karaoke_timings.json` | `python scripts/completar_karaoke_faltante.py` y luego `python generar_sitio.py` |

## SWF

Trabajo pendiente: issues de la [épica #29](https://github.com/GabrielAlejandroArroyo/mylibreria/issues/29). No integrar en `main` sin PR.