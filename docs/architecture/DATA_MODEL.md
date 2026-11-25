# Modelo de datos

Fuente de verdad: migraciones en `apps/api/alembic/versions/`. Este documento describe la
intención; si discrepa del esquema, manda la migración.

## 1. Implementado (migración 0001)

```mermaid
erDiagram
  organizations ||--o{ memberships : tiene
  users ||--o{ memberships : pertenece
  roles ||--o{ memberships : asigna
  organizations ||--o{ roles : "roles personalizados (futuro)"
  organizations ||--o{ projects : contiene
  projects ||--o{ project_members : asigna
  memberships ||--o{ project_members : "FK compuesta (org,user)"
  users ||--o{ auth_sessions : abre
  organizations ||--o{ invitations : emite
  users ||--o{ invitations : recibe
  audit_logs }o--|| organizations : "org nullable, sin FK (sobrevive borrados)"
```

| Tabla | Claves e integridad | RLS |
|---|---|---|
| organizations | `slug` único con formato validado; `status ∈ {active,suspended}` | No |
| users | email único, minúsculas (CHECK); `password_hash` nulo hasta aceptar invitación / OIDC | No |
| auth_sessions | `token_hash` (SHA-256) único; índice parcial por sesiones activas | No |
| roles | `UNIQUE NULLS NOT DISTINCT (organization_id, key)`; sistema ⇔ org nula (CHECK) | No |
| memberships | `UNIQUE (organization_id, user_id)`; `status ∈ {invited,active,suspended}` | Sí (tenant o propio usuario) |
| invitations | hash de token único; un uso; expiración | No |
| projects | `UNIQUE (organization_id, code)`; CHECK fechas; `UNIQUE (id, organization_id)` para FK compuestas | Sí |
| project_members | FK `(project_id, org)` y `(org, user)` → imposible mezclar tenants | Sí |
| audit_logs | append-only para `ito_app`; índices por org/fecha y fallos de login | Sí (org o NULL) |

## 2. Revisión crítica del listado de §30 de los requisitos

Redundancias y riesgos de múltiples fuentes de verdad detectados:

1. **`DocumentPermissions`**: no duplicar ACL de SharePoint en una tabla editable. Guardar un
   *snapshot* sincronizado de permisos de origen (con fecha) y derivar acceso; la fuente es M365.
2. **`DocumentEmbeddings` separado de `DocumentChunks`**: un chunk tiene 1 embedding por
   modelo. Usar `chunk_embeddings(chunk_id, model, vector)` para permitir re-embeddings sin
   duplicar texto.
3. **`ChangeOrderApprovals` y `ApprovalRequests`**: misma función. Un único motor
   `approval_requests` polimórfico por tipo de recurso con máquina de estados.
4. **`ProgressSnapshots` / `ActivityProgress` / `ProgressMeasurements`**: definir uno
   como hecho (medición por actividad y fecha de corte, inmutable) y los demás como vistas
   o agregados materializados.
5. **`FinancialSnapshots` vs `BudgetVersions`**: la versión del presupuesto proviene del
   archivo importado (hash + fecha de corte); el snapshot es un agregado derivado. No editar
   ambos.
6. **`Tasks` vs `Commitments` vs observaciones con plazo**: un único motor de plazos
   (`sla_items`) referenciando el recurso de origen evita reglas duplicadas.
7. **Montos**: siempre `numeric(18,4)` + `currency` + (si aplica) `fx_rate_id` con fecha y
   fuente. Nunca `float`.
8. **Toda tabla de cliente**: `organization_id NOT NULL`, RLS, índices que empiezan por
   `organization_id`, y `created_by/created_at`. Cortes y líneas base: inmutables
   (insert-only), con `superseded_by` en vez de UPDATE.

## 3. Próximas migraciones previstas
- 0002 `documents`, `document_versions` (hash, origen, estado de pipeline), `processing_jobs` (idempotencia por hash), `usage_records`.
- 0003 `budgets`, `budget_versions`, `budget_mappings` (validado_por/fecha), `purchase_orders`, `change_orders` (+ máquina de estados), `sla_rules`, `business_calendars`, `holidays`.
- 0004 `schedules`, `schedule_versions`, `baselines`, `wbs_nodes`, `activities` (O/M/P nulos desde ya, para PERT futuro), `activity_dependencies` (FS/SS/FF/SF + lag), `progress_measurements`.
