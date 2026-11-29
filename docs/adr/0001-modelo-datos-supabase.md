# 0001. Modelo de datos en Supabase para Mi Librería

- **Estado:** Aceptada
- **Fecha:** 2026-11-29
- **Issue:** #32

## Contexto

Hoy el catálogo vive en `catalogo.json` (~600+ temas con letra larga), el estado de sincronización en
`sync_estado.json`, los timings de karaoke en `docs/karaoke_timings.json` y los audios reproducibles en
`docs/audio/` y carpetas locales. La épica #29 define M4 (Supabase) antes que M5 (Vercel). Uso
**personal**, sin login de visitantes en esta fase.

Hay que decidir qué pasa a Supabase, qué permanece en archivos durante la transición y cómo el sync Suno
escribirá sin romper Pages ni el servidor local.

## Decisión

1. **Postgres (Supabase)** tendrá tres tablas de dominio: `tracks`, `sync_meta`, `karaoke_timings`.
2. **Archivos de audio** no van a filas BLOB: pasan a **Supabase Storage** (bucket `audio`, ruta
   `{track_id}.m4a`) en el issue #34/#36; hasta entonces siguen en `docs/audio/` como respaldo.
3. **Durante M4** conviven JSON y Supabase: scripts y API leen con bandera `CATALOGO_BACKEND=supabase
   |json` (por defecto `json` hasta cerrar #35).
4. **Me gusta** del navegador quedan en `localStorage` hasta una épica futura; no hay tabla de usuario.
5. **RLS:** desactivado o política abierta solo a `service_role` en backend/sync; la app pública en
   Vercel usará clave **anon** con políticas `SELECT` de solo lectura en `tracks` y `karaoke_timings`
   (se define en #33).

## Alternativas descartadas

- **Un solo JSONB en una tabla `catalog`:** simplifica migración pero dificulta búsqueda, sync
  incremental y tamaño de filas con letras completas.
- **Mantener todo en git sin Supabase:** contradice M4/M5 y el tamaño del repo.
- **Auth multiusuario desde el inicio:** fuera de alcance de la épica.

## Consecuencias

- Migración por etapas (#33–#36) con equivalencia 1:1 a los JSON actuales.
- `sincronizar.py` y `servidor.py` ganarán un adaptador de persistencia (repo pattern simple).
- Storage y DB se facturan en Supabase; conviene vigilar tamaño de audio.
- El diseño detallado (columnas, tipos) vive en `docs/supabase/modelo-datos.md`.