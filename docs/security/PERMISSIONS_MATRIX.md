# Matriz de roles y permisos — Fase 1 + documentos (DOC-01)

Fuente de verdad en código: `apps/api/app/modules/tenancy/permissions.py`.
Las migraciones 0001 y 0002 siembran el mismo catálogo; `tests/test_misc.py` verifica que coincidan.
La interfaz oculta acciones según permisos **solo por UX**; la autorización la decide el backend.

| Permiso | org_admin | manager (Jefatura) | ito | site_admin | contractor | auditor |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| org:read | ✔ | ✔ | ✔ | ✔ |  | ✔ |
| org:manage | ✔ |  |  |  |  |  |
| member:read | ✔ | ✔ | ✔ |  |  | ✔ |
| member:manage (invitar, cambiar rol, suspender) | ✔ |  |  |  |  |  |
| project:read (proyectos asignados) | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |
| project:read_all (todos los de la org) | ✔ | ✔ |  |  |  | ✔ |
| project:create | ✔ | ✔ |  |  |  |  |
| project:update | ✔ | ✔ |  |  |  |  |
| project_member:manage | ✔ | ✔ |  |  |  |  |
| dashboard:read | ✔ | ✔ | ✔ | ✔ |  | ✔ |
| audit:read | ✔ | ✔ |  |  |  | ✔ |
| document:read (proyectos visibles) | ✔ | ✔ | ✔ | ✔ |  | ✔ |
| document:upload (proyectos visibles) | ✔ | ✔ | ✔ | ✔ |  |  |

**Superadministrador SaaS** (`users.is_platform_admin`): consola `/platform` (crear/suspender
organizaciones, métricas agregadas, auditoría de plataforma). **No** obtiene permisos dentro
de ninguna organización. Acceso de soporte excepcional (temporal, autorizado por el cliente y
auditado): backlog SEC-04.

Invariantes implementadas:
- Una organización siempre conserva ≥1 `org_admin` activo (bloqueo por fila de organización).
- Un miembro suspendido o una organización suspendida pierden acceso en la siguiente petición.
- Solo se asignan a proyectos usuarios con membresía activa en la misma organización (FK compuesta).
- Un documento solo puede pertenecer a un proyecto de su misma organización (FK compuesta + RLS).
- El contratista no tiene permisos documentales hasta definir permisos por documento.

Permisos de dominio previstos (Fase 3+): `change_order:review`, `change_order:approve`,
`payment_certificate:review`, `budget:read`, `budget:map`, `schedule:baseline_approve`,
`ai:use`, `integration:manage`, `export:data`. La aprobación de NDC/EDP **nunca** se
delega a la IA.
