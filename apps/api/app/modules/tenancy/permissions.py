"""Catálogo de permisos y roles de sistema.

Fuente única de verdad del código. La migración inicial siembra los roles de sistema con
estos mismos valores; `tests/test_permissions_catalog.py` verifica que no diverjan.
Ver docs/security/PERMISSIONS_MATRIX.md.
"""

from enum import StrEnum


class P(StrEnum):
    ORG_READ = "org:read"
    ORG_MANAGE = "org:manage"
    MEMBER_READ = "member:read"
    MEMBER_MANAGE = "member:manage"
    PROJECT_READ = "project:read"  # proyectos donde el usuario es miembro
    PROJECT_READ_ALL = "project:read_all"  # todos los proyectos de la organización
    PROJECT_CREATE = "project:create"
    PROJECT_UPDATE = "project:update"
    PROJECT_MEMBER_MANAGE = "project_member:manage"
    DASHBOARD_READ = "dashboard:read"
    AUDIT_READ = "audit:read"
    DOCUMENT_READ = "document:read"  # en proyectos visibles para el usuario
    DOCUMENT_UPLOAD = "document:upload"


ALL = frozenset(P)

SYSTEM_ROLES: dict[str, tuple[str, frozenset[P]]] = {
    "org_admin": ("Administrador de organización", ALL),
    "manager": (
        "Jefatura / Gerencia",
        frozenset(
            {
                P.ORG_READ,
                P.MEMBER_READ,
                P.PROJECT_READ,
                P.PROJECT_READ_ALL,
                P.PROJECT_CREATE,
                P.PROJECT_UPDATE,
                P.PROJECT_MEMBER_MANAGE,
                P.DASHBOARD_READ,
                P.AUDIT_READ,
                P.DOCUMENT_READ,
                P.DOCUMENT_UPLOAD,
            }
        ),
    ),
    "ito": (
        "Inspector técnico de obras",
        frozenset(
            {
                P.ORG_READ,
                P.MEMBER_READ,
                P.PROJECT_READ,
                P.DASHBOARD_READ,
                P.DOCUMENT_READ,
                P.DOCUMENT_UPLOAD,
            }
        ),
    ),
    "site_admin": (
        "Administrador de obra / terreno",
        frozenset(
            {P.ORG_READ, P.PROJECT_READ, P.DASHBOARD_READ, P.DOCUMENT_READ, P.DOCUMENT_UPLOAD}
        ),
    ),
    "contractor": (
        "Contratista / proveedor",
        frozenset({P.PROJECT_READ}),
    ),
    "auditor": (
        "Auditor (solo lectura)",
        frozenset(
            {
                P.ORG_READ,
                P.MEMBER_READ,
                P.PROJECT_READ,
                P.PROJECT_READ_ALL,
                P.DASHBOARD_READ,
                P.AUDIT_READ,
                P.DOCUMENT_READ,
            }
        ),
    ),
}
