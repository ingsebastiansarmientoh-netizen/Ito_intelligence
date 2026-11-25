# Handoff — 2026-11-25 — Claude Code — Fase 1 núcleo SaaS

**Objetivo.** Primera entrega (§40): ingeniería (Parte A) + implementación funcional del núcleo SaaS (Parte B).

**Estado inicial.** Repositorio vacío (sin commits).

**Cambios.** API FastAPI (auth, orgs, miembros/invitaciones, proyectos, dashboard, auditoría,
consola SaaS), migración 0001 con RLS, frontend Next.js, pruebas, Compose, CI, documentación.

**Archivos.** Todo el repositorio (commit inicial).

**Pruebas ejecutadas (resultados reales).**
- `pytest`: 45 passed (PostgreSQL 16 local, rol `ito_app` sin ownership).
- `ruff check`, `ruff format --check`, `mypy app` (strict): OK.
- `eslint`, `tsc --noEmit`, `next build`: OK. `npm audit --omit=dev`: 0 vulnerabilidades.
- Playwright E2E (4): pasan contra API + web + BD con datos demo.
- Migración como `ito_owner` no superusuario: OK; `ito_app` sin contexto ve 0 proyectos; owner ve todos.
- `docker compose`: imágenes construidas (en el sandbox se debió inyectar la CA del proxy en
  copias temporales, no en el repo); arranque completo **no verificado** por falta de DNS/puertos
  de Docker en el sandbox.

**Bugs encontrados por las pruebas y corregidos.** IP de cliente no válida rompía el INSERT de
auditoría; `FOR UPDATE` con eager join; nombre accesible del menú colapsado.

**Decisiones.** ADR-0001 a 0006. Sesión opaca + Argon2id transitorio hasta OIDC.
ESLint 9 por compatibilidad de plugins.

**Pendientes.** Ver DEVELOPMENT_STATUS (no verificado / no implementado) y backlog P0.

**Próxima tarea recomendada.** (1) Ejecutar CI en GitHub y `docker compose up` en macOS.
(2) PoC Microsoft Graph con `Sites.Selected` en un tenant real (M365-01) — es el mayor riesgo
del producto. (3) Fase 2: DOC-01/DOC-02 con migración 0002.

**Riesgos.** El alcance de §35 es muy amplio para un MVP; ver ARCHITECTURE §1–2.
