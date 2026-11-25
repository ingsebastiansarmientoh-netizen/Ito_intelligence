# ITO Intelligence Cloud

Plataforma SaaS para gestión integral de obras, inspección técnica (ITO), administración
contractual y Project Controls. **Estado: Fase 1 (núcleo SaaS) — prototipo funcional local,
no apto para producción.** Detalle en [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md).

## Qué funciona hoy (probado)
Autenticación con sesión segura · organizaciones multi-tenant con aislamiento en 3 capas
(contexto verificado, filtros, RLS de PostgreSQL) · invitación de usuarios y roles ·
proyectos con visibilidad por rol · dashboard sin datos ficticios · consola SaaS sin acceso
a contenido de clientes · auditoría append-only.

## Estructura
```
apps/api      FastAPI + SQLAlchemy + Alembic (monolito modular)
apps/web      Next.js 16 + TypeScript estricto + Tailwind 4
infrastructure/docker   init de PostgreSQL (roles owner/app)
docs/         producto, arquitectura, ADR, seguridad, runbooks, handoffs
```

## Ejecutar en macOS
Ver [docs/runbooks/LOCAL_DEVELOPMENT.md](docs/runbooks/LOCAL_DEVELOPMENT.md).

## Documentación clave
[Requisitos](docs/product/PRODUCT_REQUIREMENTS.md) ·
[Arquitectura](docs/architecture/ARCHITECTURE.md) ·
[Modelo de datos](docs/architecture/DATA_MODEL.md) ·
[Amenazas](docs/security/THREAT_MODEL.md) ·
[Permisos](docs/security/PERMISSIONS_MATRIX.md) ·
[Roadmap y backlog](docs/product/ROADMAP_BACKLOG.md) · [ADR](docs/adr/) ·
[Reglas para agentes](AGENTS.md)
