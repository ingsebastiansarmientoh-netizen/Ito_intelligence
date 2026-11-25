# Modelo de amenazas (STRIDE) — v0.1, Fase 1

Alcance: autenticación, multi-tenancy, consola SaaS, auditoría. Se actualizará en cada fase
(documentos, IA, integraciones M365 añaden superficies nuevas: ver §4).

## 1. Activos
Datos de clientes (proyectos, futuros contratos/finanzas), credenciales y sesiones,
registro de auditoría, tokens de integración (futuro), configuración de tenants.

## 2. Fronteras de confianza
Navegador ↔ web/API (Internet) · API ↔ PostgreSQL · Superadmin ↔ datos de clientes ·
(futuro) API ↔ proveedores IA/Microsoft Graph · documentos subidos (contenido no confiable).

## 3. Amenazas y controles (estado real)

| ID | STRIDE | Amenaza | Control | Estado |
|---|---|---|---|---|
| T1 | S | Robo/adivinación de credenciales | Argon2id; error genérico; tiempo constante con hash ficticio; bloqueo tras 5 fallos/15 min por cuenta | Implementado y probado |
| T2 | S | Credential stuffing distribuido (muchas cuentas, muchas IP) | Rate limit por IP / WAF | **Pendiente** (SEC-03) |
| T3 | S | Robo de sesión | Token opaco 256 bits, solo hash SHA-256 en BD, cookie HttpOnly+SameSite=Lax+Secure (obligatorio fuera de dev), expiración 12 h, revocación en logout | Implementado |
| T4 | T | CSRF | Double-submit (cookie + cabecera `X-ITO-CSRF`) en todo método no seguro | Implementado y probado |
| T5 | I | IDOR/BOLA entre organizaciones | Contexto verificado por membresía, 404, filtro explícito, RLS, FK compuestas | Implementado y probado |
| T6 | E | Escalamiento por mass assignment | `extra="forbid"` en esquemas de entrada | Implementado y probado |
| T7 | E | Escalamiento de rol vía roles personalizados con `member:manage` | Hoy solo `org_admin` tiene `member:manage` | **Riesgo abierto** al implementar roles personalizados (SEC-05) |
| T8 | I | Superadmin accede a contenido de clientes | Sin membresía no hay acceso; consola solo con agregados `SECURITY DEFINER` | Implementado y probado |
| T9 | R | Repudio / borrado de auditoría | Auditoría en la misma transacción; `ito_app` sin UPDATE/DELETE en `audit_logs` | Implementado y probado |
| T10 | R | Auditoría con IP falsa tras proxy | Validación de IP; X-Forwarded-For solo de proxies de confianza | Parcial (configurar en despliegue) |
| T11 | D | Agotamiento de BD | `statement_timeout` 15 s, pool acotado, paginación con límite | Parcial; falta rate limit global |
| T12 | I | Fuga por errores | Manejador genérico con `request_id`; docs OpenAPI deshabilitadas en producción | Implementado |
| T13 | I | XSS | React escapa por defecto; CSP; sin `dangerouslySetInnerHTML` | Parcial: CSP usa `'unsafe-inline'` para scripts (SEC-07) |
| T14 | S | Superadmin sin MFA | Requiere OIDC+MFA | **Pendiente bloqueante para producción** (SEC-01) |
| T15 | I | Correo de usuario en auditoría de fallos | Se guarda huella SHA-256 truncada, no el correo; es seudonimización (reversible por diccionario) | Aceptado temporalmente; migrar a HMAC con clave (SEC-06) |
| T16 | T | Token de invitación interceptado | 256 bits, un uso, 72 h, solo hash en BD; en UI se usa fragmento `#token` (no llega a logs del servidor). Usuario existente debe probar su contraseña | Implementado; falta envío por correo |

## 4. Superficies futuras (diseñar antes de implementar)
- **Documentos**: malware, zip bombs, macros, SSRF por enlaces, parsers vulnerables → sandbox de procesamiento, límites CPU/memoria/tiempo, cuarentena.
- **IA**: prompt injection desde documentos/correos, exfiltración vía herramientas, mezcla de tenants en embeddings → herramientas con autorización en backend, filtro por tenant y permisos antes del retrieval, sin ejecución de código.
- **Microsoft Graph**: tokens de refresco (cifrado con KMS), permisos mínimos (`Sites.Selected`), revocación de acceso propagada a derivados (texto, embeddings).
