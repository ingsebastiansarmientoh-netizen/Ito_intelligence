# Estado del desarrollo

Última actualización: 2026-12-19 · Etapa: **Prototipo (Fase 1 + DOC-01)** — no es Alpha ni MVP.

## Implementado y verificado
| Componente | Evidencia |
|---|---|
| API núcleo SaaS (auth, orgs, miembros, proyectos, dashboard, auditoría, consola) | `apps/api/tests` — 76 pruebas pasan contra PostgreSQL 16 (2026-12-19) |
| Carga de documentos DOC-01 (validación por contenido, hash, duplicados, cuarentena, permisos, auditoría) | `tests/test_documents.py`, `tests/test_tenant_isolation.py`; prueba manual con 20 MB a través del proxy Next; ver `docs/architecture/DOCUMENTS.md` |
| Aislamiento multi-tenant (API + RLS + FK compuestas) | `tests/test_tenant_isolation.py` |
| Migración como owner **no superusuario** + RLS efectiva para `ito_app` | Verificado manualmente 2026-11-25 (ver handoff) |
| Frontend (login, invitación, selector org, dashboard, proyectos, detalle de proyecto con documentos, usuarios, auditoría, consola) | `npm run build` OK; 5 E2E Playwright pasan contra stack real (2026-12-19) |
| CI de GitHub Actions | Primera ejecución verde el 2026-12-19 (api, web, secrets-scan). Corre en push a cualquier rama: el repositorio no tiene `main` |
| Lint/tipos | ruff, mypy --strict, ESLint, tsc: sin errores |

## Existe pero NO verificado
| Componente | Motivo |
|---|---|
| `docker compose up` completo | Imágenes construyen; el sandbox de desarrollo no tenía DNS/puertos de Docker funcionales. Validar en macOS. |
| Escaneo antivirus de documentos | No existe escáner: con `ITO_DOCUMENT_SCAN_MODE=required` (obligatorio fuera de desarrollo) los documentos quedan en cuarentena sin liberarse hasta DOC-02 |

## No implementado (no prometer)
OIDC/MFA, envío de correos, pipeline documental asíncrono y antivirus (DOC-02), OCR, clasificación, búsqueda, IA, MCP, M365, contratos, NDC, EDP, presupuesto,
plazos/alertas, programación/Curva S, informes, suscripciones/facturación, medición de
consumo, despliegue cloud, observabilidad (OpenTelemetry), backups. Ver backlog.

## Deuda técnica registrada
- ESLint 9 (deprecado) porque los plugins de `eslint-config-next` aún no soportan ESLint 10 (DX-02).
- CSP con `'unsafe-inline'` en scripts (SEC-07).
- Huella de correo en auditoría con SHA-256 sin clave (SEC-06).
- Rate limit solo por cuenta, no por IP (SEC-03).
- Acciones de GitHub fijadas por tag, no por SHA (DX-01).
- Sin pruebas de concurrencia (QA-02) ni E2E en CI (QA-01).
- Documentos: posible objeto huérfano si el proceso muere entre almacenamiento y commit; sin eliminación de documentos; contratista sin acceso documental.
