"""Documentos (DOC-01): carga directa, hash, cuarentena y permisos document:*.

Revision ID: 0002_documents
Revises: 0001_core_saas
Create Date: 2026-12-19
"""

from alembic import op

revision = "0002_documents"
down_revision = "0001_core_saas"
branch_labels = None
depends_on = None

APP_ROLE = "ito_app"

# Snapshot congelado de los permisos nuevos por rol de sistema (ver permissions.py).
NEW_PERMISSIONS = {
    "org_admin": ["document:read", "document:upload"],
    "manager": ["document:read", "document:upload"],
    "ito": ["document:read", "document:upload"],
    "site_admin": ["document:read", "document:upload"],
    "auditor": ["document:read"],
}


def upgrade() -> None:
    op.execute("""
    CREATE TABLE documents (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        organization_id uuid NOT NULL,
        project_id uuid NOT NULL,
        original_filename varchar(255) NOT NULL CHECK (length(trim(original_filename)) > 0),
        extension varchar(10) NOT NULL CHECK (extension ~ '^\\.[a-z0-9]+$'),
        content_type varchar(120) NOT NULL,
        size_bytes bigint NOT NULL CHECK (size_bytes > 0),
        sha256 bytea NOT NULL CHECK (octet_length(sha256) = 32),
        storage_key varchar(300) NOT NULL UNIQUE,
        status varchar(20) NOT NULL
            CHECK (status IN ('quarantined','available','rejected')),
        scan_result varchar(20) NOT NULL
            CHECK (scan_result IN ('pending','not_scanned','clean','infected')),
        uploaded_by uuid REFERENCES users(id),
        created_at timestamptz NOT NULL DEFAULT now(),
        -- Un archivo idéntico (mismo hash) no se carga dos veces en el mismo proyecto.
        CONSTRAINT uq_documents_project_sha UNIQUE (organization_id, project_id, sha256),
        -- El documento y su proyecto pertenecen al mismo tenant (FK compuesta).
        FOREIGN KEY (project_id, organization_id)
            REFERENCES projects (id, organization_id) ON DELETE CASCADE,
        -- Un archivo disponible nunca puede figurar como infectado o pendiente.
        CHECK (status <> 'available' OR scan_result IN ('clean','not_scanned'))
    );
    CREATE INDEX ix_documents_project_time ON documents (project_id, created_at DESC);

    ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
    CREATE POLICY tenant_isolation ON documents
      USING (organization_id = app_current_org())
      WITH CHECK (organization_id = app_current_org());
    """)
    # Sin DELETE para la aplicación: la eliminación tendrá su propio flujo auditado.
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON documents TO {APP_ROLE}")
    for key, perms in NEW_PERMISSIONS.items():
        for perm in perms:
            op.execute(
                f"UPDATE roles SET permissions = array_append(permissions, '{perm}')"
                f" WHERE is_system AND key = '{key}' AND NOT ('{perm}' = ANY(permissions))"
            )


def downgrade() -> None:
    for perm in ("document:read", "document:upload"):
        op.execute(f"UPDATE roles SET permissions = array_remove(permissions, '{perm}')")
    op.execute("DROP TABLE IF EXISTS documents")
