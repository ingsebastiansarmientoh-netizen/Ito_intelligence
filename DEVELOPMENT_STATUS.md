# Estado del desarrollo

Última actualización: 2026-11-25 · Etapa: **Prototipo (Fase 1)** — no es Alpha ni MVP.

## Implementado y verificado
| Componente | Evidencia |
|---|---|
| API núcleo SaaS (auth, orgs, miembros, proyectos, dashboard, auditoría, consola) | `apps/api/tests` — 45 pruebas pasan contra PostgreSQL 16 |
| Aislamiento multi-tenant (API + RLS + FK compuestas) | `tests/test_tenant_isolation.py` |
| Migración como owner **no superusuario** + RLS efectiva para `ito_app` | Verificado manualmente 2026-11-25 (ver handoff) |
| Frontend (login, invitación, selector org, dashboard, proyectos, usuarios, auditoría, consola) | `npm run build` OK; 4 E2E Playwright pasan contra stack real |
| Lint/tipos | ruff, mypy --strict, ESLint, tsc: sin errores |

## Existe pero NO verificado
| Componente | Motivo |
|---|---|
| `docker compose up` completo | Imágenes construyen; el sandbox de desarrollo no tenía DNS/puertos de Docker funcionales. Validar en macOS. |
| CI de GitHub Actions | Escrito, aún no ejecutado en GitHub. |

## No implementado (no prometer)
OIDC/MFA, envío de correos, documentos, IA, MCP, M365, contratos, NDC, EDP, presupuesto,
plazos/alertas, programación/Curva S, informes, suscripciones/facturación, medición de
consumo, despliegue cloud, observabilidad (OpenTelemetry), backups. Ver backlog.

## Deuda técnica registrada
- ESLint 9 (deprecado) porque los plugins de `eslint-config-next` aún no soportan ESLint 10 (DX-02).
- CSP con `'unsafe-inline'` en scripts (SEC-07).
- Huella de correo en auditoría con SHA-256 sin clave (SEC-06).
- Rate limit solo por cuenta, no por IP (SEC-03).
- Acciones de GitHub fijadas por tag, no por SHA (DX-01).
- Sin pruebas de concurrencia (QA-02) ni E2E en CI (QA-01).
