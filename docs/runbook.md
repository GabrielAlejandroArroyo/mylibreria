# Runbook — Mi Librería

## Entornos

| Entorno | Qué sirve | Sync Suno |
|---------|-----------|-----------|
| Local `127.0.0.1:8765` | FastAPI + `web/` | Sí, vía API `/api/sincronizar` o `sincronizar.py` con `SUNO_COOKIE` en `.env` |
| GitHub Pages | Solo `docs/` (estático) | No directo; el catálogo es el último commit publicado |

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

## SWF

Trabajo pendiente: issues de la [épica #29](https://github.com/GabrielAlejandroArroyo/mylibreria/issues/29). No integrar en `main` sin PR.