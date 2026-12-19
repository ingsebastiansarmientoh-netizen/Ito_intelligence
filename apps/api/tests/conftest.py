"""Pruebas contra PostgreSQL real (no SQLite ni mocks): RLS, restricciones y tipos de
PostgreSQL son parte de lo que se prueba.

- La base de pruebas se crea y migra con un rol administrador (ITO_TEST_ADMIN_URL).
- La aplicación se conecta con el rol `ito_app`, sin privilegios de owner, como en producción.
"""

import os
import subprocess
import sys
import tempfile
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url

ADMIN_URL = os.environ.get(
    "ITO_TEST_ADMIN_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/postgres"
)
TEST_DB = "ito_test"
APP_PASSWORD = "ito_app_test_only"  # credencial local de pruebas, no es un secreto real
API_DIR = Path(__file__).resolve().parents[1]

_admin = make_url(ADMIN_URL)
APP_URL = _admin.set(username="ito_app", password=APP_PASSWORD, database=TEST_DB)
OWNER_URL = _admin.set(database=TEST_DB)

os.environ["ITO_DATABASE_URL"] = APP_URL.render_as_string(hide_password=False)
os.environ["ITO_ENVIRONMENT"] = "test"
os.environ["ITO_COOKIE_SECURE"] = "false"
STORAGE_DIR = Path(tempfile.mkdtemp(prefix="ito-test-storage-"))
os.environ["ITO_STORAGE_LOCAL_PATH"] = str(STORAGE_DIR)
os.environ["ITO_DOCUMENT_SCAN_MODE"] = "none"  # cada prueba de cuarentena lo cambia


def _bootstrap_database() -> None:
    eng = create_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
    with eng.connect() as c:
        c.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)"))
        c.execute(text(f"CREATE DATABASE {TEST_DB}"))
        exists = c.scalar(text("SELECT 1 FROM pg_roles WHERE rolname = 'ito_app'"))
        if not exists:
            c.execute(text(f"CREATE ROLE ito_app LOGIN PASSWORD '{APP_PASSWORD}'"))
        else:
            c.execute(text(f"ALTER ROLE ito_app LOGIN PASSWORD '{APP_PASSWORD}'"))
    eng.dispose()
    env = {**os.environ, "ITO_MIGRATION_DATABASE_URL": OWNER_URL.render_as_string(False)}
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"], cwd=API_DIR, env=env, check=True
    )


_bootstrap_database()

from fastapi.testclient import TestClient  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.main import create_app  # noqa: E402

PASSWORD = "Clave-de-prueba-segura-1"
_PASSWORD_HASH = hash_password(PASSWORD)


@pytest.fixture(scope="session")
def owner_engine() -> Iterator[Engine]:
    eng = create_engine(OWNER_URL)
    yield eng
    eng.dispose()


@pytest.fixture(autouse=True)
def _clean(owner_engine: Engine) -> None:
    with owner_engine.begin() as c:
        c.execute(
            text(
                "TRUNCATE audit_logs, documents, project_members, projects, invitations,"
                " memberships, auth_sessions RESTART IDENTITY"
            )
        )
        # DELETE (no TRUNCATE CASCADE) para conservar los roles de sistema sembrados.
        c.execute(text("DELETE FROM roles WHERE NOT is_system"))
        c.execute(text("DELETE FROM users"))
        c.execute(text("DELETE FROM organizations"))


@dataclass
class Factory:
    engine: Engine

    def org(self, name: str = "Org", slug: str | None = None, status: str = "active") -> uuid.UUID:
        with self.engine.begin() as c:
            return c.scalar(
                text(
                    "INSERT INTO organizations (name, slug, status) VALUES (:n,:s,:st) RETURNING id"
                ),
                {"n": name, "s": slug or f"org-{uuid.uuid4().hex[:8]}", "st": status},
            )

    def user(self, email: str, *, platform_admin: bool = False) -> uuid.UUID:
        with self.engine.begin() as c:
            return c.scalar(
                text(
                    "INSERT INTO users (email, full_name, password_hash, is_platform_admin)"
                    " VALUES (:e, :f, :h, :p) RETURNING id"
                ),
                {"e": email, "f": email.split("@")[0], "h": _PASSWORD_HASH, "p": platform_admin},
            )

    def member(self, org_id: uuid.UUID, user_id: uuid.UUID, role_key: str) -> uuid.UUID:
        with self.engine.begin() as c:
            return c.scalar(
                text(
                    "INSERT INTO memberships (organization_id, user_id, role_id)"
                    " SELECT :o, :u, id FROM roles WHERE key = :r AND is_system RETURNING id"
                ),
                {"o": org_id, "u": user_id, "r": role_key},
            )

    def project(self, org_id: uuid.UUID, code: str, name: str = "Proyecto") -> uuid.UUID:
        with self.engine.begin() as c:
            return c.scalar(
                text(
                    "INSERT INTO projects (organization_id, code, name)"
                    " VALUES (:o,:c,:n) RETURNING id"
                ),
                {"o": org_id, "c": code, "n": name},
            )

    def project_member(self, org_id: uuid.UUID, project_id: uuid.UUID, user_id: uuid.UUID) -> None:
        with self.engine.begin() as c:
            c.execute(
                text(
                    "INSERT INTO project_members (organization_id, project_id, user_id)"
                    " VALUES (:o, :p, :u)"
                ),
                {"o": org_id, "p": project_id, "u": user_id},
            )

    def audit_actions(self, org_id: uuid.UUID | None = None) -> list[tuple[str, str]]:
        with self.engine.begin() as c:
            rows = c.execute(
                text(
                    "SELECT action, outcome FROM audit_logs"
                    " WHERE organization_id IS NOT DISTINCT FROM :o ORDER BY id"
                ),
                {"o": org_id},
            ).all()
        return [(r[0], r[1]) for r in rows]


@pytest.fixture
def factory(owner_engine: Engine) -> Factory:
    return Factory(owner_engine)


@pytest.fixture(scope="session")
def app():  # type: ignore[no-untyped-def]
    return create_app()


@pytest.fixture
def make_client(app):  # type: ignore[no-untyped-def]
    clients: list[TestClient] = []

    def _make(email: str | None = None, password: str = PASSWORD) -> TestClient:
        client = TestClient(app)
        clients.append(client)
        client.get("/api/v1/auth/csrf")
        client.headers["X-ITO-CSRF"] = client.cookies["ito_csrf"]
        if email:
            r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
            assert r.status_code == 200, r.text
            client.headers["X-ITO-CSRF"] = client.cookies["ito_csrf"]
        return client

    yield _make
    for c in clients:
        c.close()
