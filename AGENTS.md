# AGENTS.md — Reglas operativas compartidas (Codex, Claude Code y humanos)

Este es el **único** documento de reglas para agentes. `CLAUDE.md` solo lo referencia.
No dependas de memoria de conversaciones: el estado vive en este repositorio.

## Leer antes de cambiar código
1. `DEVELOPMENT_STATUS.md` (qué existe y qué no)
2. `docs/product/PRODUCT_REQUIREMENTS.md` (fuente maestra) y `docs/product/ROADMAP_BACKLOG.md`
3. `docs/architecture/ARCHITECTURE.md`, `docs/adr/`, `docs/security/`
4. El último archivo de `docs/handoffs/`

## Reglas no negociables
- **Multi-tenant**: toda tabla con datos de cliente lleva `organization_id NOT NULL`, RLS
  (`app_current_org()`), filtro explícito y prueba de acceso cruzado en
  `apps/api/tests/test_tenant_isolation.py`. El contexto se obtiene con `deps.org_context` /
  `deps.require(P.X)`; nunca de un campo enviado por el cliente. Fuga entre tenants = bloqueante.
- **Autorización en el backend** con permisos de `app/modules/tenancy/permissions.py`. Un
  permiso nuevo exige migración que actualice roles de sistema + actualizar
  `docs/security/PERMISSIONS_MATRIX.md`.
- **Auditoría** en la misma transacción que la acción (`audit.record` antes de `commit`).
- **Esquemas de entrada** con `extra="forbid"`.
- **Dinero**: `Decimal`/`numeric`, nunca float. **Fechas/plazos/finanzas**: código
  determinista, nunca IA (ADR-0006).
- **Sin datos ficticios** en la UI: estados explícitos ("Sin información", etc.).
- **Migraciones** solo vía Alembic, sin importar código de la app; nunca editar una migración
  ya integrada a `main`.
- **Secretos**: nunca en código, Git, logs ni respuestas de API.
- **Prohibido sin autorización humana**: desplegar, crear recursos cloud con costo, borrar
  datos, force-push a ramas compartidas, deshabilitar o debilitar pruebas.
- No declarar algo "implementado" sin pruebas que lo ejerzan. Reporta resultados reales.

## Comandos
```bash
# API (desde apps/api, con venv activo y PostgreSQL local; ver docs/runbooks/LOCAL_DEVELOPMENT.md)
ruff check . && ruff format --check . && mypy app && pytest
# Web (desde apps/web)
npm run lint && npm run typecheck && npm run build
# E2E (stack levantado y datos demo)
ITO_SEED_PASSWORD=... npm run e2e
```

## Flujo de trabajo
Tarea → archivos afectados → criterios de aceptación → rama propia (o worktree) →
implementar en cambios pequeños → pruebas → docs + `DEVELOPMENT_STATUS.md` → handoff en
`docs/handoffs/AAAA-MM-DD-<agente>-<tema>.md` → revisión independiente → corrección →
merge con aprobación humana. Dos agentes no editan los mismos archivos a la vez.

## Roles por defecto (configurables)
- Codex: implementación (backend, frontend, migraciones, integraciones, pruebas).
- Claude Code: revisión de arquitectura, seguridad y requisitos; pruebas adicionales;
  tareas asignadas.
- El revisor ejecuta las pruebas y lee el código; no acepta afirmaciones del implementador.
  Coincidencia entre modelos no es evidencia. Cambios en auth, tenancy, permisos o finanzas
  requieren revisión humana.

## Plantilla de handoff
Objetivo · Estado inicial · Cambios · Archivos modificados · Pruebas ejecutadas y resultado
real · Decisiones · Problemas pendientes · Próxima tarea recomendada · Riesgos.
