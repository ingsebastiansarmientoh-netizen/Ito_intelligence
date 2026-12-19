# Handoff — 2026-12-19 — Claude Code — CI + DOC-01 carga de documentos

**Objetivo.** (1) Hacer que la CI se ejecute. (2) Implementar DOC-01 (Fase 2): carga de
documentos con validación MIME/tamaño, hash, cuarentena, almacenamiento y aislamiento tenant.

**Estado inicial.** Fase 1 local, 45 pruebas. La CI nunca había corrido: solo se disparaba en
`main`, rama que no existe (la rama por defecto es `claude/ito-intelligence-cloud-spec-f6f0vj`).

**Cambios.**
- CI: `push` a cualquier rama + `workflow_dispatch`.
- API: módulo `app/modules/documents` (validación por contenido, almacenamiento local atómico,
  router de carga/listado/metadatos/descarga), migración `0002_documents` (tabla, RLS, FK
  compuesta, unicidad por hash, GRANT sin DELETE, permisos en roles de sistema), configuración
  `ITO_STORAGE_*`, `ITO_DOCUMENT_MAX_BYTES`, `ITO_DOCUMENT_SCAN_MODE`.
- Web: detalle de proyecto con sección Documentos; enlace desde la lista de proyectos;
  `proxyClientMaxBodySize` en el proxy de Next.
- Compose: volumen `docstore`, modo de escaneo `none` solo en desarrollo.
- Docs: `docs/architecture/DOCUMENTS.md`, matriz de permisos, estado, backlog, changelog, runbook.

**Pruebas ejecutadas y resultado real.**
- `pytest`: 76 passed (PostgreSQL 16 local). `ruff check`, `ruff format --check`, `mypy app`: OK.
- `npm run lint`, `typecheck`, `build`: OK. Playwright E2E: 5 passed contra stack real.
- Migración 0002 con owner **no superusuario**: upgrade → downgrade → upgrade OK.
- Manual a través del proxy Next (puerto 3000): carga de 20 MB 201 y descarga byte a byte
  idéntica; 51 MB → 413; duplicado → 409; carga cortada a mitad → auditada `interrupted`, sin
  temporales ni objetos huérfanos.
- CI en GitHub: primera ejecución verde (api, web, secrets-scan) en el commit del disparador.

**Bugs encontrados por las pruebas y corregidos.** El proxy de Next cortaba cuerpos en 10 MB
(socket hang up). Una desconexión del cliente durante la carga producía 500.

**Decisiones.**
- Carga como cuerpo binario + `?filename=` en vez de multipart: permite cortar al superar el
  límite sin recibir todo el archivo y evita una dependencia de parser multipart.
- Tipo determinado por contenido, no por `Content-Type` del cliente.
- Duplicado por proyecto (no por organización).
- Sin escáner: `required` deja todo en cuarentena; `none` solo en desarrollo, rotulado en UI.
- Contratista sin permisos documentales; auditor solo lectura.

**Requiere revisión humana (AGENTS.md).** Cambios en permisos (nuevos `document:*`, roles de
sistema) y en una tabla con RLS. Revisar `alembic/versions/0002_documents.py`,
`app/modules/tenancy/permissions.py` y `app/modules/documents/router.py`.

**Problemas pendientes.** Escáner antivirus y worker (DOC-02); limpieza de objetos huérfanos;
eliminación/versionado de documentos; permisos por documento (contratistas); Blob Storage y
URLs firmadas (OPS-01); E2E en CI (QA-01).

**Próxima tarea recomendada.** DOC-02 (cola + worker idempotente + escaneo antivirus que libere
la cuarentena). En paralelo, el usuario: PoC M365 (M365-01) en un tenant real.

**Riesgos.** Con `required` y sin escáner, nadie puede descargar documentos fuera de desarrollo.
