# Mi Librería

Reproductor web para tu biblioteca Suno: explorar temas, escuchar con embed o audio local, letras y karaoke. Uso personal.

App publicada: https://gabrielalejandroarroyo.github.io/mylibreria/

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

- **GitHub Pages** publica la carpeta `docs/` desde la rama `main`.
- El workflow [.github/workflows/sincronizar.yml](.github/workflows/sincronizar.yml) regenera el sitio en cada ejecución.
- **Vercel (M5):** build estático sin FastAPI — `python scripts/preparar_build_vercel.py` (o `vercel.json`). Variables de build: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` → `public-config.js`. Ver [ADR 0002](docs/adr/0002-front-estatico-vercel.md).
- Detalle operativo (con/sin cookie, Pages vs local): [docs/runbook.md](docs/runbook.md).

## Método SWF

Este repo usa [SWF Asistente](https://github.com/GabrielAlejandroArroyo/swf-asistente): épica e issues en GitHub, una rama por cambio, integración por PR. En Cursor: comandos `SWF:Construir`, `SWF:Chequeo`, `SWF:Documenta`.

Stack: propio (FastAPI + JavaScript vanilla + scripts Python)
Escala: prototipo
Deploy: GitHub Pages (`docs/`)