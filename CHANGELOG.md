# Changelog
Formato basado en Keep a Changelog. Versionado semántico desde 1.0.

## [Sin publicar]
### Añadido
- DOC-01: carga y descarga de documentos por proyecto con validación por contenido, límite de
  tamaño en streaming, SHA-256, rechazo de duplicados, cuarentena configurable, auditoría y
  aislamiento multi-tenant (migración 0002, permisos `document:read` y `document:upload`).
- Página de detalle de proyecto con la sección Documentos.
### Cambiado
- La CI corre en push a cualquier rama (el repositorio no tiene `main`).
- El proxy de Next acepta cuerpos hasta el límite de documentos + 1 MiB (antes 10 MB).

## [0.1.0] — 2026-11-25 (no publicado)
### Añadido
- Núcleo SaaS: organizaciones, usuarios, invitaciones, roles de sistema, proyectos,
  asignación a proyectos, dashboard inicial, consola SaaS, auditoría.
- Seguridad: Argon2id, sesiones opacas revocables, CSRF double-submit, bloqueo por fallos,
  RLS en PostgreSQL, FK compuestas entre tenants, auditoría append-only, cabeceras de seguridad.
- 45 pruebas de backend contra PostgreSQL real; 4 pruebas E2E Playwright.
- Docker Compose, CI (GitHub Actions), documentación de ingeniería y ADR 0001–0006.
