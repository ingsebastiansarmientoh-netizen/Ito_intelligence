"""Núcleo SaaS: organizaciones, usuarios, sesiones, roles, membresías, proyectos, auditoría + RLS.

Revision ID: 0001_core_saas
Revises:
Create Date: 2026-11-25
"""

from alembic import op

revision = "0001_core_saas"
down_revision = None
branch_labels = None
depends_on = None

APP_ROLE = "ito_app"

# Snapshot congelado de los roles de sistema (ver app/modules/tenancy/permissions.py).
# Las migraciones no importan código de la aplicación para ser reproducibles en el tiempo.
_ALL = [
    "org:read",
    "org:manage",
    "member:read",
    "member:manage",
    "project:read",
    "project:read_all",
    "project:create",
    "project:update",
    "project_member:manage",
    "dashboard:read",
    "audit:read",
]
SYSTEM_ROLES = {
    "org_admin": ("Administrador de organización", _ALL),
    "manager": (
        "Jefatura / Gerencia",
        [
            "org:read",
            "member:read",
            "project:read",
            "project:read_all",
            "project:create",
            "project:update",
            "project_member:manage",
            "dashboard:read",
            "audit:read",
        ],
    ),
    "ito": (
        "Inspector técnico de obras",
        ["org:read", "member:read", "project:read", "dashboard:read"],
    ),
    "site_admin": (
        "Administrador de obra / terreno",
        ["org:read", "project:read", "dashboard:read"],
    ),
    "contractor": ("Contratista / proveedor", ["project:read"]),
    "auditor": (
        "Auditor (solo lectura)",
        [
            "org:read",
            "member:read",
            "project:read",
            "project:read_all",
            "dashboard:read",
            "audit:read",
        ],
    ),
}


def upgrade() -> None:
    op.execute("""
    CREATE TABLE organizations (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        name varchar(200) NOT NULL CHECK (length(trim(name)) > 0),
        slug varchar(80) NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
        status varchar(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended')),
        created_at timestamptz NOT NULL DEFAULT now()
    );

    CREATE TABLE users (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        email varchar(320) NOT NULL CHECK (email = lower(email) AND position('@' in email) > 1),
        full_name varchar(200) NOT NULL,
        password_hash text,
        is_platform_admin boolean NOT NULL DEFAULT false,
        is_active boolean NOT NULL DEFAULT true,
        created_at timestamptz NOT NULL DEFAULT now(),
        last_login_at timestamptz
    );
    CREATE UNIQUE INDEX uq_users_email ON users (email);

    CREATE TABLE auth_sessions (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        token_hash bytea NOT NULL UNIQUE,
        created_at timestamptz NOT NULL DEFAULT now(),
        expires_at timestamptz NOT NULL,
        revoked_at timestamptz,
        ip inet,
        user_agent varchar(400)
    );
    CREATE INDEX ix_auth_sessions_user ON auth_sessions (user_id) WHERE revoked_at IS NULL;

    CREATE TABLE roles (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        organization_id uuid REFERENCES organizations(id) ON DELETE CASCADE,
        key varchar(60) NOT NULL,
        name varchar(120) NOT NULL,
        permissions varchar(60)[] NOT NULL DEFAULT '{}',
        is_system boolean NOT NULL DEFAULT false,
        CHECK (is_system = (organization_id IS NULL)),
        UNIQUE NULLS NOT DISTINCT (organization_id, key)
    );

    CREATE TABLE memberships (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        organization_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
        user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        role_id uuid NOT NULL REFERENCES roles(id),
        status varchar(20) NOT NULL DEFAULT 'active' CHECK (status IN ('invited','active','suspended')),
        created_at timestamptz NOT NULL DEFAULT now(),
        UNIQUE (organization_id, user_id)
    );
    CREATE INDEX ix_memberships_user ON memberships (user_id);

    CREATE TABLE invitations (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        organization_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
        user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        token_hash bytea NOT NULL UNIQUE,
        created_by uuid REFERENCES users(id),
        created_at timestamptz NOT NULL DEFAULT now(),
        expires_at timestamptz NOT NULL,
        accepted_at timestamptz
    );

    CREATE TABLE projects (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        organization_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
        code varchar(40) NOT NULL CHECK (length(trim(code)) > 0),
        name varchar(200) NOT NULL CHECK (length(trim(name)) > 0),
        description text,
        client_name varchar(200),
        location varchar(200),
        status varchar(20) NOT NULL DEFAULT 'planning'
            CHECK (status IN ('planning','active','suspended','closing','closed')),
        start_date date,
        end_date date,
        created_by uuid REFERENCES users(id),
        created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now(),
        CHECK (end_date IS NULL OR start_date IS NULL OR end_date >= start_date),
        UNIQUE (organization_id, code),
        CONSTRAINT uq_projects_id_org UNIQUE (id, organization_id)
    );

    CREATE TABLE project_members (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        organization_id uuid NOT NULL,
        project_id uuid NOT NULL,
        user_id uuid NOT NULL,
        created_at timestamptz NOT NULL DEFAULT now(),
        UNIQUE (project_id, user_id),
        FOREIGN KEY (project_id, organization_id)
            REFERENCES projects (id, organization_id) ON DELETE CASCADE,
        FOREIGN KEY (organization_id, user_id)
            REFERENCES memberships (organization_id, user_id) ON DELETE CASCADE
    );
    CREATE INDEX ix_project_members_user ON project_members (user_id);

    CREATE TABLE audit_logs (
        id bigserial PRIMARY KEY,
        occurred_at timestamptz NOT NULL DEFAULT now(),
        organization_id uuid,
        actor_user_id uuid,
        action varchar(80) NOT NULL,
        resource_type varchar(60),
        resource_id varchar(80),
        outcome varchar(20) NOT NULL CHECK (outcome IN ('success','denied','failure')),
        ip inet,
        user_agent varchar(400),
        request_id varchar(64),
        details jsonb NOT NULL DEFAULT '{}'
    );
    CREATE INDEX ix_audit_org_time ON audit_logs (organization_id, occurred_at DESC);
    CREATE INDEX ix_audit_login_failures ON audit_logs ((details->>'email_fp'), occurred_at)
        WHERE action = 'auth.login' AND outcome = 'failure';
    """)

    # ---------------- Row-Level Security (defensa en profundidad) ----------------
    op.execute("""
    CREATE FUNCTION app_current_org() RETURNS uuid LANGUAGE sql STABLE AS
      $$ SELECT nullif(current_setting('app.current_org_id', true), '')::uuid $$;
    CREATE FUNCTION app_current_user() RETURNS uuid LANGUAGE sql STABLE AS
      $$ SELECT nullif(current_setting('app.current_user_id', true), '')::uuid $$;

    ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
    CREATE POLICY tenant_isolation ON projects
      USING (organization_id = app_current_org())
      WITH CHECK (organization_id = app_current_org());

    ALTER TABLE project_members ENABLE ROW LEVEL SECURITY;
    CREATE POLICY tenant_isolation ON project_members
      USING (organization_id = app_current_org())
      WITH CHECK (organization_id = app_current_org());

    ALTER TABLE memberships ENABLE ROW LEVEL SECURITY;
    CREATE POLICY tenant_or_self ON memberships
      USING (organization_id = app_current_org() OR user_id = app_current_user())
      WITH CHECK (organization_id = app_current_org());

    ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
    CREATE POLICY tenant_isolation ON audit_logs
      USING (organization_id IS NOT DISTINCT FROM app_current_org())
      WITH CHECK (organization_id IS NOT DISTINCT FROM app_current_org());

    -- Métricas agregadas para la consola SaaS: solo conteos, nunca contenido de clientes.
    CREATE FUNCTION platform_organization_stats()
      RETURNS TABLE (organization_id uuid, member_count bigint, project_count bigint)
      LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
        SELECT o.id,
               (SELECT count(*) FROM memberships m WHERE m.organization_id = o.id AND m.status = 'active'),
               (SELECT count(*) FROM projects p WHERE p.organization_id = o.id)
        FROM organizations o
      $$;
    REVOKE ALL ON FUNCTION platform_organization_stats() FROM PUBLIC;
    """)

    # ---------------- Privilegios del rol de aplicación ----------------
    op.execute(f"""
    DO $$ BEGIN
      IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP_ROLE}') THEN
        RAISE EXCEPTION 'El rol {APP_ROLE} debe existir antes de migrar (ver infrastructure/docker/postgres)';
      END IF;
    END $$;
    GRANT SELECT, INSERT, UPDATE, DELETE ON organizations, users, auth_sessions, roles,
        memberships, invitations, projects, project_members TO {APP_ROLE};
    -- Auditoría append-only para la aplicación.
    GRANT SELECT, INSERT ON audit_logs TO {APP_ROLE};
    GRANT USAGE ON SEQUENCE audit_logs_id_seq TO {APP_ROLE};
    GRANT EXECUTE ON FUNCTION app_current_org(), app_current_user(),
        platform_organization_stats() TO {APP_ROLE};
    """)

    for key, (name, perms) in SYSTEM_ROLES.items():
        arr = "ARRAY[" + ",".join(f"'{p}'" for p in perms) + "]::varchar(60)[]"
        op.execute(
            f"INSERT INTO roles (organization_id, key, name, permissions, is_system) "
            f"VALUES (NULL, '{key}', '{name}', {arr}, true)"
        )


def downgrade() -> None:
    op.execute("""
    DROP FUNCTION IF EXISTS platform_organization_stats();
    DROP TABLE IF EXISTS audit_logs, project_members, projects, invitations, memberships,
        roles, auth_sessions, users, organizations CASCADE;
    DROP FUNCTION IF EXISTS app_current_org();
    DROP FUNCTION IF EXISTS app_current_user();
    """)
