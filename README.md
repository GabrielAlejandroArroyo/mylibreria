# Mi Librería

Reproductor web para tu biblioteca Suno: explorar temas, escuchar con embed o audio local, letras y karaoke. Uso personal.

App publicada (Vercel): https://mylibreria.vercel.app — hasta el primer deploy con secrets, usá GitHub Pages: https://gabrielalejandroarroyo.github.io/mylibreria/

## Qué hace

- Lista y busca temas con navegación por estilos y “me gusta”.
- Reproduce un tema a la vez (embed Suno o archivo en `docs/audio/`).
- Muestra letra y karaoke cuando hay timings en `docs/karaoke_timings.json`.
- En local: sincroniza la biblioteca con tu cuenta Suno y sirve la API.

## Supabase local (sin proyecto en la nube)

Con Docker Desktop: `.\scripts\supabase-local.ps1 -Start` → ver [docs/infra/stack-local-docker.md](docs/infra/stack-local-docker.md).

## Cómo correrla en tu compu

1. Python 3.12+.
2. Crear entorno e instalar dependencias:

   ```powershell
   cd D:\mylibreria
   python -m venv .venv
   .\.venv\Scripts\pip install -r requirements.txt
   ```

3. Copiar `.env.example` a `.env` y completar variables (ver tabla).
4. Arrancar el servidor:

   ```powershell
   .\iniciar.bat
   ```

   Equivalente manual: `python -m uvicorn servidor:app --host 127.0.0.1 --port 8765`

5. Abrir http://127.0.0.1:8765/

Regenerar sitio estático (como en CI):

```powershell
python generar_sitio.py
```

Sincronizar Suno desde terminal (requiere cookie en `.env`):

```powershell
python sincronizar.py --publicar-web
```

En tu PC el sync actualiza `catalogo.json`, `temas.json`, etc. para escuchar en local, pero **no** tenés que commitear eso: el catálogo publicado lo escribe GitHub Actions. Los archivos del catálogo quedan en `skip-worktree` (automático al sincronizar o con `python scripts/git_catalog_local.py`). Para alinear `main` con GitHub: `.\scripts\alinear-main.ps1` (hace `pull` sin conflictos). En Vercel: **Actualizar biblioteca**.

## Pruebas

```powershell
.\.venv\Scripts\pytest
```

- En cada PR a `main`, GitHub Actions corre el workflow **Tests** (`.github/workflows/tests.yml`).
- Comprobación manual: http://127.0.0.1:8765/api/ping

## Variables

| Variable | Para qué | Dónde |
|----------|----------|--------|
| `SUNO_COOKIE` | Sesión Suno (sync y descifrado de audio) | Archivo `.env` local; secret `SUNO_COOKIE` en GitHub Actions |
| `OPENAI_API_KEY` | Karaoke opcional con GPT | `.env` y/o secret `OPENAI_API_KEY` en Actions |
| `SUPABASE_URL` / `SUPABASE_PUBLISHABLE_KEY` | Base de datos y API REST | [.env.example](.env.example); ver [supabase/README.md](supabase/README.md) |
| `SUPABASE_SERVICE_ROLE_KEY` | Sync escribe catálogo (#36) | Solo `.env` / GitHub Secrets |

Nunca commitees `.env`. El repositorio ignora `.env` y `.env.*` excepto `.env.example`.

## Publicar

- **Vercel (producción):** cada push a `main` corre [.github/workflows/deploy.yml](.github/workflows/deploy.yml). Primera vez: [docs/infra/vercel-setup.md](docs/infra/vercel-setup.md).
- **GitHub Pages (transición):** `docs/` en `main`; workflow [.github/workflows/sincronizar.yml](.github/workflows/sincronizar.yml). Ver [transición Pages → Vercel](docs/infra/transicion-pages-vercel.md).
- Build estático: `python scripts/preparar_build_vercel.py` o `vercel.json`. Variables `NEXT_PUBLIC_SUPABASE_*` → `public-config.js` ([ADR 0002](docs/adr/0002-front-estatico-vercel.md)).
- Operación (sync, secrets): [docs/runbook.md](docs/runbook.md).

## Método SWF

Este repo usa [SWF Asistente](https://github.com/GabrielAlejandroArroyo/swf-asistente): épica e issues en GitHub, una rama por cambio, integración por PR. En Cursor: comandos `SWF:Construir`, `SWF:Chequeo`, `SWF:Documenta`.

Stack: propio (FastAPI + JavaScript vanilla + scripts Python)
Escala: prototipo
Deploy: Vercel (Actions) + GitHub Pages en transición