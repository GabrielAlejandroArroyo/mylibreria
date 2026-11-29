# 0002. Front estático en Vercel (sin FastAPI en el mismo proceso)

- **Estado:** Aceptada
- **Fecha:** 2026-11-29
- **Issue:** #37

## Contexto

Mi Librería hoy sirve el reproductor desde `web/` vía GitHub Pages (`docs/`) y el sync/audio desde
FastAPI local (`servidor.py`). M5 pide Vercel sin acoplar el front al proceso Python del servidor.

## Decisión

1. **Vercel** publica un **sitio estático** (`outputDirectory: docs`) generado por
   `scripts/preparar_build_vercel.py` (config pública + `generar_sitio.py`).
2. **FastAPI** queda para desarrollo local y para futuras rutas serverless (#38), no en el build de
   producción del front.
3. Variables **públicas** de Supabase se inyectan en build como `NEXT_PUBLIC_*` y quedan en
   `public-config.js` (`window.ML_PUBLIC`).
4. El catálogo en Vercel sigue usando `temas.json` del repo hasta que el front consuma Supabase
   directo (#35 en browser / issue posterior).

## Alternativas descartadas

- **Next.js completo:** más peso para un SPA ya hecho en `web/`; se vuelve a evaluar si el sync
  necesita SSR.
- **FastAPI en el mismo contenedor Vercel:** no encaja en el modelo estático + Actions del kit SWF.

## Consecuencias

- `catalog_tags.py` evita que el build importe FastAPI.
- `vercel.json` con `git.deploymentEnabled: false` hasta el workflow de deploy (#38).