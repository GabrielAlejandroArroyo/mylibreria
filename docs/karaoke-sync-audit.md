# Auditoría: audio y letra (karaoke) — issue #50

Fecha: 2026-11-29. Alcance: código en `web/app.js`, catálogo publicado en `docs/`, timings en `docs/karaoke_timings.json`.

## Resumen ejecutivo

| Modo | Dónde | Audio real | Reloj del karaoke | Sincronía esperada hoy |
|------|--------|------------|-------------------|-------------------------|
| **Servidor local** | `http://127.0.0.1:8765` | `<audio>` vía `/api/audio/{id}` (archivos en `docs/audio/`) | `audio.currentTime` + offset manual | **Buena** si los timings del tema son correctos |
| **Vercel / GitHub Pages** | `mylibreria.vercel.app` | iframe Suno (`suno.com/embed/...?autoplay=1`) | Reloj de pared: `Date.now()` − inicio − **lead** estimado | **Frágil**: no lee el audio del iframe; el lead fijo suele desfasar la letra |

En el sitio publicado, si no hay `audio_web` local, el front intenta **`<audio>`** con la URL CloudFront del clip (`CLOUDFRONT_CLIP`) antes de recurrir al embed Suno (cambio #51). Si el clip no carga, cae al embed con reloj estimado.

## Hallazgos por criterio del #50

### 1. Reproducir con archivo local (`docs/audio`)

- Con el API local activo, `playTrack` usa `audio.src = /api/audio/{id}` y el karaoke usa `audio.currentTime` (`playbackElapsed()`).
- **Observación:** la letra va **alineada al elemento audio**; si suena mal, suele ser por timings incorrectos en `karaoke_timings.json`, no por el reloj.
- **Sin API local** pero con `audio_web` en el catálogo: mismo reloj HTML5 (hoy no aplica en `docs/temas.json`).

### 2. Preview Suno (embed)

- Sin `localApi` y sin `audio_web`, se usa `playInPage` → iframe + `startEmbedClock(Date.now())`.
- `playbackElapsed()` en embed: `(Date.now() - embedStarted) / 1000 - audioLeadSec + offset`.
- `audioLeadSec` viene de `embedLeadForTrack()`:
  - `meta.lead` en `karaoke_timings` si existe;
  - si no, heurística por **modelo** (`MODEL_EMBED_LEAD`, ej. v3 ≈ 1.16 s);
  - si no, **1.15 s** fijos (`SUNO_AUTOPLAY_LEAD`).
- **Observación:** el iframe de Suno **no** reporta posición de reproducción a la página. El karaoke **adivina** el tiempo. Suele verse la letra **adelantada o atrasada** respecto a lo que escuchás, según el clip y la latencia del embed. Los botones ± en la ficha solo compensan a mano (`localStorage`).

### 3. Tema con `karaoke_timings` vs sin ellos

- Al cargar el catálogo, `loadKaraokeTimings()` lee `karaoke_timings.json` y llena `karaokeMeta`.
- `karaokeTimelineForTrack()`:
  - **Con** `meta.starts[]`: líneas en los instantes del JSON (`buildLineTimelineFromStarts`).
  - **Sin** meta: reparto **proporcional** por largo de línea entre intro/outro fijos (`buildLineTimeline`) — aproximación, no coincide con la grabación.
- Cobertura actual (catálogo): **588 / 616** temas con `starts` en `docs/karaoke_timings.json`; **28** dependen del reparto uniforme.

## Causas raíz (para #51–#52)

1. **Dos relojes distintos:** HTML5 audio (local) vs reloj de pared (embed en producción).
2. **Lead fijo en embed** sin feedback del reproductor Suno.
3. **Producción sin `audio_web`:** no hay camino a `<audio>` en Vercel con el catálogo actual.
4. **28 temas sin timings reales:** letra “a ojo” por duración.

## Recomendaciones de trabajo siguiente

| Prioridad | Issue | Acción |
|-----------|-------|--------|
| Alta | #51 | Unificar reloj: preferir `<audio>` cuando exista `docs/audio/*.m4a` / `audio_web`; en embed, calibrar lead o escuchar eventos si Suno los expone |
| Alta | #52 | Publicar `audio_web` en el sitio y/o mejorar pipeline `generar_karaoke` para los 28 temas sin `starts` |
| Media | #53 | UX scroll/fill (ya existe; pulir cuando el reloj sea estable) |

## Cómo volver a verificar (manual)

1. **Local:** `python -m uvicorn main:app --port 8765` → abrir ficha, play, comparar oreja vs línea amarilla.
2. **Vercel:** mismo tema en `https://mylibreria.vercel.app` → suele desfasarse más que en local.
3. **Timings:** abrir `docs/karaoke_timings.json` y buscar el `id` del tema; si no está, el front usa reparto uniforme.