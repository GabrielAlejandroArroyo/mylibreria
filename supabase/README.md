# Supabase — Mi Librería

## Recomendado: local en Docker (sin cupo en la nube)

Si ya tenés 2 proyectos en el plan gratis o no querés un proyecto cloud para este repo:

```powershell
.\scripts\supabase-local.ps1 -Start
.\scripts\supabase-local.ps1 -PrintEnv   # pegar en .env
python scripts/verificar_supabase.py
```

Guía completa: [docs/infra/stack-local-docker.md](../infra/stack-local-docker.md). Varios repos: [puertos-por-proyecto.md](../infra/puertos-por-proyecto.md).

## Crear el proyecto en la nube (opcional)

1. Entrá a [supabase.com](https://supabase.com) → **New project**.
2. Nombre sugerido: `mylibreria`. Región cercana. **Enable Data API**.
3. En **Project Settings → API Keys**, copiá **Project URL** y la **Publishable key** (`sb_publishable_…`).
4. Local: pegalas en `.env` (ver `.env.example`). **No** commitees secretos.

## Aplicar el esquema

1. Abrí el SQL Editor del proyecto: `https://supabase.com/dashboard/project/<ref>/sql/new`
   (`<ref>` es el subdominio de la Project URL).
2. Pegá el contenido de `supabase/migrations/20261129120000_initial_schema.sql` y **Run**.
3. Comprobá en **Table Editor**: `tracks`, `sync_meta`, `karaoke_timings`.
4. En **Storage**, bucket `audio` (público lectura).

## Verificar conexión (opcional)

Con URL y publishable key en `.env`:

```powershell
python scripts/verificar_supabase.py
```

Debe responder `ok` y listar las tres tablas.

## Migrar catálogo JSON (#34)

Con Supabase arriba y **`SUPABASE_SERVICE_ROLE_KEY`** en `.env` (sale de `supabase status` en local):

```powershell
python scripts/migrar_catalogo_supabase.py --dry-run
python scripts/migrar_catalogo_supabase.py
```

El script hace **upsert** por `id` (idempotente). Al terminar, `remote_non_error` debe coincidir con `expected_non_error` del `catalogo.json` (sin filas `estado: error`).

## Leer catálogo desde la app (#35)

En `.env`:

```env
CATALOG_SOURCE=supabase
```

Levantá Supabase, migrá si hace falta, y arrancá el servidor. `/api/temas` y `/temas.json` salen de la base. Si Supabase no responde, la UI muestra el mensaje de error (no pantalla vacía).

## Sync escribe en Supabase (#36)

Con `SUPABASE_SERVICE_ROLE_KEY`, cada `sincronizar.py` (local o Actions con cookie) hace upsert de `tracks` y `sync_meta`. Sin service role solo actualiza JSON como antes.

## Variables

Ver `.env.example`. El **service role** solo va en `.env` local y en GitHub Secrets para sync (#36); nunca en el front ni en git.