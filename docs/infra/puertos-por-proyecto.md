# Puertos locales — un stack por proyecto

En **Windows**, evitá puertos en el rango que reserva Hyper-V (suele incluir ~54222–54521). `mylibreria` usa **55321+**.

Cada repo con carpeta `supabase/` levanta **sus propios contenedores Docker** (`project_id` en `config.toml`). No consume proyectos del plan gratis en supabase.com (límite 2 activos).

## Asignación sugerida

| Proyecto (carpeta) | `project_id` | API | Postgres | Studio | Mailpit |
|-------------------|--------------|-----|----------|--------|---------|
| `mylibreria` | `mylibreria` | **55321** | **55322** | **55323** | **55324** (+ analytics **55327**) |
| otro proyecto (defecto CLI) | _(basename)_ | 54321 | 54322 | 54323 | 54324 |
| `app-2` (ejemplo) | `app-2` | 54531 | 54532 | 54533 | 54534 |
| `mi-primera-app` | `mi-primera-app` | 54341 | 54342 | 54343 | 54344 |

En cada repo editá `supabase/config.toml` → sección `[api].port`, `[db].port`, `[studio].port`, `[inbucket].port`.

## Vercel en local

Vercel no corre en el mismo compose: usá `npx vercel dev` en la carpeta del front cuando llegue M5, apuntando a `SUPABASE_URL` local o al túnel que uses.