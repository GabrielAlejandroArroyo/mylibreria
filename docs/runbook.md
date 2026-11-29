# Runbook — Mi Librería

## Entornos

| Entorno | Qué sirve | Sync Suno |
|---------|-----------|-----------|
| Local `127.0.0.1:8765` | FastAPI + `web/` | Sí, vía API `/api/sincronizar` o `sincronizar.py` con `SUNO_COOKIE` en `.env` |
| Vercel | `docs/` del build Actions | No directo; catálogo embebido en deploy |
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

La cookie caduca: si el sync falla en Actions, renovala en el navegador (sesión suno.com), actualizá el secret y volvé a ejecutar el workflow manualmente.

### Verificar sync exitoso

- Actions: job en verde; commit «Publicar sitio y actualizar biblioteca» si hubo cambios.
- Revisar `sync_estado.json` y cantidad de temas en `catalogo.json` / `docs/temas.json`.
- Con `SUNO_COOKIE` configurado, el job corre `scripts/validar_sync_estado.py` después de `sincronizar.py` (comprueba `ultima_sync` ISO). Si el sync falla, **no** llega al paso Publicar (no se commitea estado a medias).
- **Ejecución manual:** Actions → Sincronizar Suno → Run workflow. Desactivá `skip_sync` para traer temas de Suno; activalo para solo regenerar `docs/` sin API.

### Commit opcional tras sync

Si no hay cambios en catálogo ni sitio, el paso Publicar no crea commit (comportamiento esperado). Si hubo sync con temas nuevos, revisá que `sync_estado.json` incluya `ultima_sync` actualizado en el commit.

## Qué ve el usuario en Pages sin cookie nueva

- La web sigue funcionando con el catálogo ya publicado.
- «Actualizar biblioteca» en Pages no trae temas nuevos de la cuenta; el mensaje en UI indica usar el reproductor local o configurar el secret en GitHub.

## Qué ve el usuario en local

- Sync requiere servidor en el puerto **8765** y `SUNO_COOKIE` en `.env`.
- Si falta cookie, `sincronizar.py` termina con error explícito (`Falta SUNO_COOKIE`).

## Fallos frecuentes

| Síntoma | Acción |
|---------|--------|
| Sync local falla al instante | Revisar `.env` y renovar cookie Suno |
| Pages desactualizada respecto a la cuenta | Configurar o renovar `SUNO_COOKIE` en Actions y disparar workflow |
| Karaoke sin línea activa | Falta timing en `docs/karaoke_timings.json`; opcional regenerar con scripts de karaoke |
| Letra desfasada del audio | Ver [karaoke-sync-audit.md](karaoke-sync-audit.md): en Vercel suele ser embed + lead fijo; en local suele ir con `audio.currentTime` |
| Faltan timings en `karaoke_timings.json` | `python scripts/completar_karaoke_faltante.py` y luego `python generar_sitio.py` |

## SWF

Trabajo pendiente: issues de la [épica #29](https://github.com/GabrielAlejandroArroyo/mylibreria/issues/29). No integrar en `main` sin PR.