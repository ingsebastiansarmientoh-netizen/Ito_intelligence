# Arquitectura — ITO Intelligence Cloud

Estado: **Fase 1 (núcleo SaaS) implementada y probada localmente**. Fecha: 2026-11-25.
Requisitos maestros: [`docs/product/PRODUCT_REQUIREMENTS.md`](../product/PRODUCT_REQUIREMENTS.md).
Decisiones: [`docs/adr/`](../adr/).

---

## 1. Evaluación crítica de viabilidad

**Veredicto:** el producto es viable y tiene un diferenciador real (relacionar contrato,
presupuesto, NDC, EDP, programación y correos con trazabilidad). **El alcance del "MVP
comercial" definido en §35 no es un MVP**: es un producto de 12–24 meses para un equipo
pequeño. Desarrollarlo completo antes de vender maximiza el riesgo.

Problemas concretos detectados en la especificación:

| # | Problema | Consecuencia | Propuesta |
|---|----------|--------------|-----------|
| V1 | §35 exige ~30 módulos (SharePoint, Outlook, IA, NDC, EDP, presupuesto, Curva S, informes, suscripciones, HA…) antes del primer cobro. | Meses sin validar disposición de pago. | Definir una **cuña (wedge)** vendible: control presupuestario desde el Excel oficial en SharePoint + NDC con evaluación de saldo + Curva S física + motor de plazos. Outlook, informes avanzados y facturación automática pasan a Beta. Ver §2. |
| V2 | La conexión a Microsoft 365 de **clientes corporativos** (mandantes, constructoras) depende de que su TI otorgue consentimiento administrativo. Muchas lo bloquean por política. | El diferenciador "sin doble digitación" puede quedar inutilizable en clientes grandes. | PoC de Graph en **un tenant real de un cliente piloto** antes de Fase 3; diseñar con `Sites.Selected` + carga manual como plan B de primera clase. |
| V3 | Excel de jefatura como fuente oficial: valores cacheados de fórmulas, celdas combinadas, hojas que cambian de estructura. | Cálculos financieros sobre datos incorrectos. | Mapeo versionado + validación humana + controles de cuadratura + bloqueo si la estructura cambió. Nunca recalcular fórmulas. |
| V4 | Codex + Claude Code "revisándose mutuamente". | Falsa sensación de verificación: dos modelos pueden equivocarse igual. | La verificación real son las **pruebas automatizadas y la revisión humana** de cambios sensibles (auth, tenancy, finanzas). Ya reflejado en AGENTS.md. |
| V5 | Uso de documentos de un proyecto cerrado real. | Riesgo legal/contractual (confidencialidad con mandante). | Autorización escrita y anonimización antes de cargar cualquier documento. |
| V6 | IA como núcleo de valor con costos variables por token. | Margen negativo en clientes intensivos. | Medición de costo por tenant desde Fase 2 y cuotas por plan antes de cobrar. |

## 2. Alcance del MVP recomendado (cuña) vs. §35

| Etapa | Contenido | Criterio de salida |
|---|---|---|
| **Alpha interna** (Fases 1–2) | Núcleo SaaS (hecho), carga documental, clasificación, búsqueda con citas, asistente de solo lectura. | Uso diario por el autor en el proyecto laboratorio (§36). |
| **Beta piloto** (Fases 3 + 5 parcial) | Presupuesto desde Excel (mapeo validado), OC, NDC con evaluación de saldo preliminar, motor de plazos y alertas, Curva S física desde Excel/XML MS Project, líneas base. SharePoint solo lectura si la PoC lo permite; si no, carga manual. | 2–3 clientes piloto usando el producto semanalmente; métricas de precisión ≥ umbral acordado. |
| **MVP comercial** | Lo anterior + EDP, OIDC/SSO+MFA, informes Word/PDF, Outlook lectura+borradores, medición de consumo, planes y cobro (puede ser manual al inicio), despliegue cloud con backups probados. | Cumple §38 (Definition of Done) y pruebas de restauración. |

No se usa la etiqueta "MVP comercial" hasta cumplir controles mínimos de seguridad,
autorización y recuperación (§35).

## 3. Arquitectura recomendada

```
 Navegador ──HTTPS──► [WAF/CDN] ──► web (Next.js, mismo origen)
                                     │  rewrites /api/*
                                     ▼
                                 api (FastAPI, monolito modular) ──► PostgreSQL (RLS)
                                     │ outbox (futuro)                 ▲
                                     ▼                                 │
                                 cola ──► workers (documentos, IA, sync M365, alertas)
                                                    │
                                     almacenamiento de objetos (cifrado, URLs firmadas)
```

- **Monolito modular** (`apps/api/app/modules/<dominio>`) + **workers** separados cuando
  exista procesamiento pesado (Fase 2). Sin microservicios ni Kubernetes.
- **Mismo origen** para web y API (rewrites): cookies de sesión first-party, sin CORS.
- **PostgreSQL** como única fuente de verdad transaccional; pgvector se incorporará en Fase 2
  (YAGNI hasta entonces).
- **IA fuera del camino crítico**: permisos, fechas, cálculos financieros y alertas son
  código determinista (ADR-0006).

## 4. Alternativas descartadas

| Alternativa | Motivo del descarte |
|---|---|
| Microservicios / Kubernetes | Sin escala ni equipo que lo justifique; costo operacional alto. |
| Django | Válido; se prefiere FastAPI por contratos Pydantic/OpenAPI explícitos y workers Python compartiendo dominio. Admin de Django no compensa (la consola SaaS tiene requisitos propios de privacidad). |
| JWT stateless para sesiones web | No revocable sin lista negra; se eligió sesión opaca en BD (revocación inmediata, auditada). |
| Base de datos por tenant desde el inicio | Costo y operación de migraciones N veces; se reserva para Enterprise. |
| SQLite en pruebas | No ejercita RLS, tipos ni restricciones de PostgreSQL. |
| Redis desde el día 1 | Sin necesidad concreta: el rate limit de login usa la auditoría en PostgreSQL. |
| shadcn/ui, TanStack Query/Table | Pospuestos (YAGNI) en Fase 1; se incorporarán cuando haya tablas/estados complejos (Fase 3). |

## 5. Azure vs AWS

Verificado en esta sesión (fuentes públicas, nov-2026): **Azure Chile Central** está en
disponibilidad general desde 2025 con 3 zonas de disponibilidad; **AWS South America (Chile)**
fue anunciada para fines de 2026 y, según las fuentes consultadas, estaba en acceso temprano
para clientes seleccionados (GA no confirmada). **No se consultaron precios**: deben tomarse de
las calculadoras oficiales antes de decidir. La disponibilidad de cada servicio concreto en la
región Chile (p. ej. PostgreSQL Flexible Server, Container Apps, Document Intelligence) **no
fue verificada** y es un prerrequisito.

| Criterio | Azure | AWS |
|---|---|---|
| Región en Chile | GA (Chile Central) | Acceso temprano / GA pendiente de confirmar |
| Integración Microsoft 365 / Entra | Nativa (mismo directorio, identidades administradas) | Vía Graph igualmente; sin ventaja |
| Contenedores administrados | Container Apps (simple) | ECS Fargate (maduro) |
| PostgreSQL administrado | Flexible Server (zonal HA, PITR) | RDS PostgreSQL (Multi-AZ, PITR) |
| OCR/extracción | Document Intelligence | Textract |
| Identidad clientes | Entra External ID | Cognito |

**Recomendación provisional: Azure**, por región local en GA y afinidad con el ecosistema
Microsoft 365 de los clientes objetivo. Decisión final condicionada a: (1) verificar
disponibilidad de servicios en Chile Central, (2) comparar costos con hipótesis de §9,
(3) revisar requisitos de residencia de datos de clientes piloto. Ver ADR-0005.

## 6. Stack (justificado en ADR-0002/0003)

Backend: Python 3.13, FastAPI, SQLAlchemy 2.1, Alembic, Pydantic 2, psycopg 3, Argon2id.
Frontend: Next.js 16 (App Router), React 19, TypeScript 5.9 estricto, Tailwind 4.
Pruebas: pytest contra PostgreSQL real; Playwright E2E. Calidad: ruff, mypy strict, ESLint.
Versiones fijadas con ≥2 semanas de publicación.

## 7. Arquitectura multi-tenant (ADR-0001)

1. **Contexto derivado del servidor.** El `org_id` de la ruta solo se acepta si el usuario
   autenticado tiene membresía activa en una organización activa (`deps.org_context`). Si no:
   **404** (no revela existencia).
2. **Filtro explícito en cada consulta** (`organization_id == ctx.org_id`).
3. **Row-Level Security en PostgreSQL** (defensa en profundidad): cada transacción fija
   `app.current_org_id` / `app.current_user_id` vía `set_config(..., true)`; la app se conecta
   con `ito_app`, que no es owner ni `BYPASSRLS`. Tablas con RLS: `projects`,
   `project_members`, `memberships`, `audit_logs`.
4. **Integridad entre tenants por FK compuestas** (`project_members` → `projects(id, org)` y
   `memberships(org, user)`).
5. **Consola SaaS sin acceso a contenido**: solo conteos vía función `SECURITY DEFINER`.
6. Pruebas obligatorias de acceso cruzado: `tests/test_tenant_isolation.py` (bloqueantes).

Tablas sin RLS (justificado): `users`, `auth_sessions` (necesarias antes de conocer el
tenant), `roles` (sin datos sensibles), `invitations` (búsqueda por hash de token),
`organizations`. Revisar al añadir cada nueva tabla de dominio: **toda tabla con datos de
cliente debe tener `organization_id NOT NULL` + RLS**.

## 8. Estrategia de costos (FinOps)

Sin precios inventados. Hipótesis a cuantificar con calculadoras oficiales:

| Escenario | Supuestos | Componentes |
|---|---|---|
| Desarrollo local | 1 dev | Docker local, costo cloud 0 |
| Piloto cloud | 3 orgs, 15 usuarios, 5 proyectos, 20 GB docs | 1 réplica web+api (Container Apps), PostgreSQL Flexible pequeño sin HA, Blob, Key Vault |
| Producción inicial | 20 orgs, 150 usuarios | 2+ réplicas, PostgreSQL con HA zonal + PITR, WAF, monitoreo |
| Enterprise | BD dedicada opcional | Por contrato |

Mecanismos a implementar antes de cobrar: tabla `usage_records` (tokens, OCR, almacenamiento,
CPU de workers por tenant), cuotas por plan, alertas de presupuesto, deduplicación por hash,
procesamiento incremental, elección de modelo por tarea.

## 9. Riesgos y dependencias

| Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|
| Bloqueo de consentimiento M365 en clientes | Alta | Alto | PoC temprana, `Sites.Selected`, carga manual |
| Fuga entre tenants | Baja | Crítico | 3 capas + pruebas bloqueantes + revisión humana |
| Alucinación IA en datos financieros/contractuales | Media | Alto | Cálculo determinista, citas obligatorias, evaluaciones |
| Calidad de Excel/MPP heterogénea | Alta | Alto | Mapeos validados, matriz de formatos por versión |
| Licencias (MPXJ, Autodesk APS) | Media | Medio | Revisión legal antes de integrar |
| Ley 21.719 (datos personales) | Media | Alto | Evaluación legal antes de Beta (no es asesoría jurídica) |
| Dependencia de un único desarrollador + IA | Alta | Alto | Documentación, handoffs, CI obligatoria |
