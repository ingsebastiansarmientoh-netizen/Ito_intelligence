# Changelog
Formato basado en Keep a Changelog. Versionado semántico desde 1.0.

## [0.1.0] — 2026-11-25 (no publicado)
### Añadido
- Núcleo SaaS: organizaciones, usuarios, invitaciones, roles de sistema, proyectos,
  asignación a proyectos, dashboard inicial, consola SaaS, auditoría.
- Seguridad: Argon2id, sesiones opacas revocables, CSRF double-submit, bloqueo por fallos,
  RLS en PostgreSQL, FK compuestas entre tenants, auditoría append-only, cabeceras de seguridad.
- 45 pruebas de backend contra PostgreSQL real; 4 pruebas E2E Playwright.
- Docker Compose, CI (GitHub Actions), documentación de ingeniería y ADR 0001–0006.
