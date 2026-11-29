# Stack local en Docker (sin proyecto nuevo en la nube)

Para desarrollo cuando **no podés** (o no querés) crear otro proyecto en Supabase Cloud.

## Qué corre dónde

| Pieza | Cómo se levanta | Docker |
|-------|-----------------|--------|
| Supabase (DB, API, Storage, Studio) | `scripts/supabase-local.ps1` → `supabase start` | Sí (contenedores del CLI) |
| API FastAPI | `docker compose up api` o `iniciar.bat` en el host | Opcional (compose `mylibreria`) |
| Vercel | `vercel dev` (M5) | No (CLI) |

Cada repo es un **`project_id`** distinto → contenedores y volúmenes separados.

## Requisitos

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) en marcha.
- Node.js (para `npx supabase@latest`).
- No hace falta `supabase login` solo para stack local.

## Pasos — mylibreria

1. Desde la raíz del repo:

   ```powershell
   .\scripts\supabase-local.ps1 -Start
   ```

   Aplica migraciones en `supabase/migrations/` (equivalente a `db reset` la primera vez).

2. Volcá claves locales al `.env`:

   ```powershell
   .\scripts\supabase-local.ps1 -PrintEnv
   ```

   Pegá las líneas en `.env` (sin commitear).

3. Verificá:

   ```powershell
   python scripts/verificar_supabase.py
   ```

4. (Opcional) API en contenedor:

   ```powershell
   docker compose up --build api
   ```

   Abrí http://127.0.0.1:8765/

5. Studio: http://127.0.0.1:55323 (puertos en `supabase/config.toml`)

## Parar este proyecto (no afecta otros repos)

```powershell
.\scripts\supabase-local.ps1 -Stop
```

## Producción

- **Supabase Cloud** o **Vercel**: solo cuando integres M4/M5 en la épica y tengas cupo de proyectos.
- El SQL del repo es el mismo: en cloud pegás la migración; en local la aplica el CLI.