# Roadmap, backlog priorizado y criterios de aceptación

Prioridad: P0 bloquea la siguiente etapa · P1 necesario para la etapa · P2 mejora.

## Roadmap (ajustado a la cuña recomendada en ARCHITECTURE.md §2)

| Fase | Estado | Nota |
|---|---|---|
| 0 Ingeniería y viabilidad | Parcial | Faltan: PoC M365 en tenant real, costos con calculadora oficial, revisión legal Ley 21.719 |
| 1 Núcleo SaaS | **Hecho (local)** | Sin despliegue cloud, sin OIDC/MFA |
| 2 Documentos + IA | **En curso** | DOC-01 hecho (local, 2026-12-19). Siguiente: DOC-02 (worker + antivirus) |
| 3 Finanzas (presupuesto, OC, NDC) + plazos | Planificado | Núcleo de la cuña |
| 5 Programación + Curva S | Planificado | Adelantar respecto de Fase 4 |
| 4 Microsoft 365 | PoC ya; integración según resultado | |
| 6–10 | Según §34 | |

## Backlog

| ID | P | Ítem | Criterio de aceptación |
|---|---|---|---|
| SEC-01 | P0 (antes de cualquier usuario externo) | OIDC (Entra ID / External ID) + MFA obligatorio para superadmin y org_admin | Login federado; superadmin sin MFA no accede; pruebas de integración con IdP simulado y prueba manual con tenant real |
| SEC-02 | P0 | Envío de invitaciones por correo (sin exponer token en API) | El token no aparece en respuestas de API en producción |
| SEC-03 | P0 | Rate limiting por IP y global (WAF o middleware) | Pruebas de carga muestran 429 bajo abuso |
| OPS-01 | P0 | Despliegue piloto en cloud con IaC (Terraform), secretos en Key Vault, backups PITR | Restauración probada y documentada en runbook |
| M365-01 | P0 | PoC Graph: `Sites.Selected`, lectura de Excel de presupuesto, delta query | Informe con resultado en tenant real del piloto |
| DOC-01 ✔ local | P1 | Carga de documentos: validación MIME/tamaño, hash, cuarentena, almacenamiento de objetos | Duplicado detectado por hash; archivo no permitido rechazado; prueba de aislamiento tenant |
| DOC-02 | P1 | Pipeline asíncrono (worker + cola + idempotencia + DLQ) | Worker caído reanuda sin duplicar; prueba automatizada |
| AI-01 | P1 | Adaptador de proveedor IA (Claude/OpenAI) + medición de tokens por tenant | Cambio de modelo por configuración; `usage_records` poblado |
| AI-02 | P1 | Búsqueda híbrida con citas y filtro de permisos previo al retrieval | Respuesta sin cita = no se muestra como hecho; prueba de no fuga entre tenants |
| FIN-01 | P1 | Importación de presupuesto Excel con mapeo validado por humano | No se usa en cálculos sin validación; cambio de estructura bloquea |
| FIN-02 | P1 | NDC con máquina de estados configurable | Transición no autorizada → 403/409; historial completo |
| FIN-03 | P1 | Evaluación preliminar de saldo para adicional (determinista, Decimal) | Casos: saldo insuficiente, monedas incompatibles, OC duplicada, concurrencia |
| SLA-01 | P1 | Motor de plazos con calendario hábil Chile, feriados configurables, America/Santiago | Vencimiento en feriado, DST, alerta deduplicada |
| SCH-01 | P1 | Importación XML MS Project / Excel → WBS, actividades, ponderaciones, línea base | Ponderaciones inconsistentes detectadas; padre/hijo no duplicados |
| SCH-02 | P1 | Curva S física (programado vs real por corte) | Desviación en p.p.; sin valores reales futuros |
| SEC-04 | P2 | Acceso de soporte excepcional (consentimiento del cliente, temporal, auditado) | |
| SEC-05 | P2 | Roles personalizados con prevención de escalamiento (no otorgar permisos que el actor no tiene) | |
| SEC-06 | P2 | Huella de correo con HMAC + clave en secret manager | |
| SEC-07 | P2 | CSP con nonces (eliminar `'unsafe-inline'` en scripts) | |
| QA-01 | P1 | E2E Playwright en CI con stack completo | |
| QA-02 | P2 | Prueba de concurrencia del invariante "último administrador" | |
| DX-01 | P2 | Fijar GitHub Actions por SHA; Dependabot | |
| DX-02 | P2 | Volver a ESLint 10 cuando `eslint-config-next` lo soporte | |
| UX-01 | P2 | Modo oscuro con selector manual, buscador global, atajos | |

## Definition of Done
Ver PRODUCT_REQUIREMENTS §38. Además, para este repositorio: CI verde, pruebas de
aislamiento multi-tenant verdes, documentación y `DEVELOPMENT_STATUS.md` actualizados,
handoff en `docs/handoffs/`.
