# Modelo de datos — Supabase (épica #29, M4)

Documento de acuerdo para issues #33–#36. Referencia: [ADR 0001](../adr/0001-modelo-datos-supabase.md).

## Resumen rápido

| Qué | Supabase (definitivo M4) | JSON / archivos (temporal) |
|-----|--------------------------|----------------------------|
| Metadatos de temas + letra | Tabla `tracks` | `catalogo.json` hasta #35 |
| Estado sync (última sync, ids nuevos) | Tabla `sync_meta` | `sync_estado.json` hasta #36 |
| Timings karaoke | Tabla `karaoke_timings` | `docs/karaoke_timings.json` hasta migración |
| Audio reproducible | Storage `audio/{id}.m4a` | `docs/audio/`, `playable/` |
| Me gusta UI | — | `localStorage` (sin cambio) |
| Sesión Suno | — | `.env` / GitHub Secrets |

## Diagrama

```mermaid
erDiagram
  tracks ||--o| karaoke_timings : "track_id"
  sync_meta ||--|| tracks : "referencia lógica"

  tracks {
    uuid id PK "Suno clip id"
    text titulo
    text estilo
    text letra
    text descripcion
    numeric duracion_seg
    timestamptz creado
    timestamptz actualizado
    text modelo
    text version_modelo
    text autor
    text usuario
    text url_suno
    text portada
    text estado
    text error
    boolean instrumental
    boolean me_gusta_catalogo
    int reproducciones
    boolean publica
    text audio_storage_path
  }

  sync_meta {
    text id PK "singleton: default"
    timestamptz ultima_sync
    text[] nuevos
    text[] conocidos
  }

  karaoke_timings {
    uuid track_id PK, FK
    numeric lead
    text method
    jsonb starts
    jsonb ends
    text modelo
    timestamptz actualizado
  }
```

## Tabla `tracks`

Equivalente a cada elemento de `catalogo.json` (excepto `archivo` local, reemplazado por storage).

| Columna | Tipo | Notas |
|---------|------|--------|
| `id` | `uuid` PK | Suno `id` |
| `titulo` | `text` not null | |
| `estilo` | `text` | |
| `letra` | `text` | Puede ser larga |
| `descripcion` | `text` | |
| `duracion_seg` | `numeric` | |
| `creado` | `timestamptz` | ISO Suno |
| `actualizado` | `timestamptz` | |
| `modelo` | `text` | |
| `version_modelo` | `text` | expuesto como `modelo` en UI API |
| `autor` | `text` | |
| `usuario` | `text` | |
| `url_suno` | `text` | |
| `portada` | `text` URL | |
| `estado` | `text` | `bajado`, `error`, etc. |
| `error` | `text` | |
| `instrumental` | `boolean` default false | |
| `me_gusta_catalogo` | `boolean` | valor Suno, no likes UI |
| `reproducciones` | `int` default 0 | |
| `publica` | `boolean` default false | |
| `audio_storage_path` | `text` | p.ej. `audio/{id}.m4a` en bucket |

Índices sugeridos: `creado desc`, `estado`, `gin` full text en `titulo`+`estilo` (opcional en #33).

Filas con `estado = 'error'` no se listan en la app (misma regla que hoy).

## Tabla `sync_meta`

Una fila (`id = 'default'`) o último run según implementación #36.

| Columna | Tipo | Notas |
|---------|------|--------|
| `id` | `text` PK | `'default'` |
| `ultima_sync` | `timestamptz` | |
| `nuevos` | `text[]` | ids Suno marcados nuevos |
| `conocidos` | `text[]` | ids ya vistos (opcional, hoy en state) |

La UI calcula badge `nuevo` si `track.id = any(nuevos)` (como ahora con `sync_estado.json`).

## Tabla `karaoke_timings`

Una fila por tema con karaoke generado.

| Columna | Tipo | Notas |
|---------|------|--------|
| `track_id` | `uuid` PK, FK → `tracks.id` | |
| `lead` | `numeric` | offset segundos |
| `method` | `text` | `estructura-ia`, whisper, etc. |
| `starts` | `jsonb` | array de números |
| `ends` | `jsonb` | array de números |
| `modelo` | `text` | opcional |
| `actualizado` | `timestamptz` | |

## Storage

- Bucket: `audio`, público lectura para Vercel/Pages.
- Objeto: `{track_id}.m4a`.
- Sync sube solo si tamaño &lt; umbral actual de publicación web (mantener regla de `sincronizar.py`).

## Orden de issues M4

1. **#33** — SQL en `supabase/migrations/` creando lo anterior.
2. **#34** — script `migrar_a_supabase.py` desde JSON.
3. **#35** — lectura en `servidor.py` / front.
4. **#36** — escritura en sync.

## Listo cuando (#32)

- [x] Este documento y el ADR nombran tablas para temas, sync y karaoke.
- [x] Queda explícito qué sigue en JSON/audio hasta cerrar #35/#36.