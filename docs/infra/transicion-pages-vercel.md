# Transición GitHub Pages → Vercel

## Hoy (convivencia)

| Canal | Workflow | URL |
|-------|----------|-----|
| **Vercel (principal objetivo)** | `deploy.yml` en cada push a `main` | `swf.json` → `app_url` |
| **GitHub Pages (legacy)** | `sincronizar.yml` commitea `docs/` | `pages_url` en `swf.json` |

Ambos pueden correr en el mismo merge: **no se pisan** (Vercel sirve su build; Pages sirve el commit en `docs/`).

## Plan

1. Completar secrets Vercel y primer deploy en verde (#39).
2. Usar la URL **Vercel** en README, épica y bookmarks nuevos.
3. **Pages** queda como respaldo hasta aviso explícito: el bookmark viejo sigue mostrando el último `docs/` commiteado (puede estar un commit atrás de Vercel).
4. Cuando Vercel sea estable: desactivar Pages en repo settings o dejar solo `sincronizar` sin depender de Pages para usuarios finales.

## Bookmarks

No hay redirect automático desde `*.github.io` hacia Vercel sin cambiar el repo de Pages. Quien tenga el bookmark de Pages sigue entrando ahí; la UI muestra la fecha del catálogo publicado (M3). Para migrar: compartir el enlace `.vercel.app`.