# Supabase — Mi Librería

## Crear el proyecto (una vez)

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

## Variables

Ver `.env.example`. El **service role** solo va en `.env` local y en GitHub Secrets para sync (#36); nunca en el front ni en git.