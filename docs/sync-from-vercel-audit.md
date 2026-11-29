# Auditoría — «Actualizar biblioteca» (M7)

## Antes

| Host | Click en `#sync-btn` |
|------|----------------------|
| `127.0.0.1:8765` | `POST /api/sincronizar` con cookie en servidor |
| `mylibreria.vercel.app` | Solo `GET temas.json` (recarga catálogo del deploy) |

El sync real siempre dependía de **SUNO_COOKIE** en GitHub Actions o en `.env` local.

## Después (esta rama)

| Host | Comportamiento |
|------|----------------|
| Local | Sin cambio |
| Vercel (con `GITHUB_SYNC_DISPATCH_TOKEN`) | `POST /api/sync-trigger` → workflow **Sincronizar Suno** → polling `GET /api/sync-status` → `reloadCatalogFromPublished()` |
| Vercel (sin token) | Mensaje claro + recarga catálogo publicado |

Secretos que nunca salen al navegador: `SUNO_COOKIE`, `GITHUB_SYNC_DISPATCH_TOKEN`.