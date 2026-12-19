"""Pruebas de aislamiento multi-tenant. Un fallo aquí es BLOQUEANTE para cualquier despliegue."""

import uuid

import pytest
from conftest import APP_URL
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError


@pytest.fixture
def two_orgs(factory):
    a = factory.org("Org A", "org-a")
    b = factory.org("Org B", "org-b")
    ua = factory.user("admin@a.cl")
    ub = factory.user("admin@b.cl")
    factory.member(a, ua, "org_admin")
    factory.member(b, ub, "org_admin")
    pa = factory.project(a, "A-001", "Proyecto secreto A")
    pb = factory.project(b, "B-001", "Proyecto secreto B")
    return {"a": a, "b": b, "pa": pa, "pb": pb}


def test_user_cannot_list_projects_of_another_org(two_orgs, make_client):
    client = make_client("admin@a.cl")
    r = client.get(f"/api/v1/orgs/{two_orgs['b']}/projects")
    assert r.status_code == 404  # no revela existencia


def test_user_cannot_read_foreign_project_through_own_org_path(two_orgs, make_client):
    client = make_client("admin@a.cl")
    r = client.get(f"/api/v1/orgs/{two_orgs['a']}/projects/{two_orgs['pb']}")
    assert r.status_code == 404


def test_user_cannot_create_project_in_another_org(two_orgs, make_client):
    client = make_client("admin@a.cl")
    r = client.post(f"/api/v1/orgs/{two_orgs['b']}/projects", json={"code": "X", "name": "X"})
    assert r.status_code == 404


def test_client_supplied_organization_id_in_body_is_rejected(two_orgs, make_client):
    client = make_client("admin@a.cl")
    r = client.post(
        f"/api/v1/orgs/{two_orgs['a']}/projects",
        json={"code": "X", "name": "X", "organization_id": str(two_orgs["b"])},
    )
    assert r.status_code == 422


def test_cannot_read_foreign_members_audit_or_dashboard(two_orgs, make_client):
    client = make_client("admin@a.cl")
    for path in ("members", "audit-logs", "dashboard"):
        assert client.get(f"/api/v1/orgs/{two_orgs['b']}/{path}").status_code == 404


def test_suspended_organization_is_inaccessible(factory, make_client):
    org = factory.org("Suspendida", "susp", status="suspended")
    uid = factory.user("u@s.cl")
    factory.member(org, uid, "org_admin")
    client = make_client("u@s.cl")
    assert client.get(f"/api/v1/orgs/{org}/projects").status_code == 404
    assert client.get("/api/v1/auth/me").json()["memberships"] == []


def test_random_org_id_is_not_found(two_orgs, make_client):
    client = make_client("admin@a.cl")
    assert client.get(f"/api/v1/orgs/{uuid.uuid4()}/projects").status_code == 404


# ---------- Defensa en profundidad: RLS en PostgreSQL con el rol de aplicación ----------


@pytest.fixture
def app_engine():
    eng = create_engine(APP_URL)
    yield eng
    eng.dispose()


def test_rls_hides_rows_without_tenant_context(two_orgs, app_engine):
    with app_engine.begin() as c:
        assert c.scalar(text("SELECT count(*) FROM projects")) == 0


def test_rls_restricts_rows_to_current_org(two_orgs, app_engine):
    with app_engine.begin() as c:
        c.execute(
            text("SELECT set_config('app.current_org_id', :o, true)"), {"o": str(two_orgs["a"])}
        )
        names = c.scalars(text("SELECT name FROM projects")).all()
    assert names == ["Proyecto secreto A"]


def test_rls_blocks_writes_into_another_org(two_orgs, app_engine):
    with pytest.raises(ProgrammingError, match="row-level security"), app_engine.begin() as c:
        c.execute(
            text("SELECT set_config('app.current_org_id', :o, true)"), {"o": str(two_orgs["a"])}
        )
        c.execute(
            text("INSERT INTO projects (organization_id, code, name) VALUES (:b,'Z','Z')"),
            {"b": two_orgs["b"]},
        )


def test_app_role_cannot_tamper_with_audit_log(two_orgs, app_engine):
    with pytest.raises(ProgrammingError, match="permission denied"), app_engine.begin() as c:
        c.execute(text("DELETE FROM audit_logs"))


def test_project_member_must_belong_to_same_org(two_orgs, factory):
    from sqlalchemy.exc import IntegrityError

    ub = factory.user("x@b.cl")
    factory.member(two_orgs["b"], ub, "ito")
    with pytest.raises(IntegrityError):
        # Proyecto de A con usuario que solo es miembro de B: la FK compuesta lo impide.
        factory.project_member(two_orgs["a"], two_orgs["pa"], ub)


# ---------- Documentos (DOC-01) ----------

_PDF = b"%PDF-1.7\n%%EOF\n"


def _upload(client, org, project, name="a.pdf", data=_PDF):
    return client.post(
        f"/api/v1/orgs/{org}/projects/{project}/documents?filename={name}",
        content=data,
        headers={"Content-Type": "application/octet-stream"},
    )


def test_documents_are_isolated_between_orgs(two_orgs, make_client):
    doc_b = _upload(make_client("admin@b.cl"), two_orgs["b"], two_orgs["pb"]).json()["id"]
    client = make_client("admin@a.cl")
    base_b = f"/api/v1/orgs/{two_orgs['b']}/projects/{two_orgs['pb']}/documents"
    base_a_with_pb = f"/api/v1/orgs/{two_orgs['a']}/projects/{two_orgs['pb']}/documents"
    assert client.get(base_b).status_code == 404
    assert client.get(f"{base_b}/{doc_b}/content").status_code == 404
    assert client.get(base_a_with_pb).status_code == 404
    assert client.get(f"{base_a_with_pb}/{doc_b}/content").status_code == 404
    assert _upload(client, two_orgs["b"], two_orgs["pb"]).status_code == 404
    assert _upload(client, two_orgs["a"], two_orgs["pb"]).status_code == 404


def test_same_file_in_two_orgs_is_not_a_duplicate(two_orgs, make_client):
    assert _upload(make_client("admin@a.cl"), two_orgs["a"], two_orgs["pa"]).status_code == 201
    assert _upload(make_client("admin@b.cl"), two_orgs["b"], two_orgs["pb"]).status_code == 201


def test_rls_hides_documents_without_context_and_blocks_cross_org_insert(
    two_orgs, make_client, app_engine
):
    _upload(make_client("admin@a.cl"), two_orgs["a"], two_orgs["pa"])
    with app_engine.begin() as c:
        assert c.scalar(text("SELECT count(*) FROM documents")) == 0
        c.execute(
            text("SELECT set_config('app.current_org_id', :o, true)"), {"o": str(two_orgs["b"])}
        )
        assert c.scalar(text("SELECT count(*) FROM documents")) == 0
    with pytest.raises(ProgrammingError, match="row-level security"), app_engine.begin() as c:
        c.execute(
            text("SELECT set_config('app.current_org_id', :o, true)"), {"o": str(two_orgs["a"])}
        )
        c.execute(
            text(
                "INSERT INTO documents (organization_id, project_id, original_filename,"
                " extension, content_type, size_bytes, sha256, storage_key, status, scan_result)"
                " VALUES (:b, :pb, 'x.pdf', '.pdf', 'application/pdf', 1,"
                " decode(repeat('00', 32), 'hex'), 'k', 'available', 'clean')"
            ),
            {"b": two_orgs["b"], "pb": two_orgs["pb"]},
        )


def test_document_cannot_point_to_project_of_another_org(two_orgs, factory):
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError), factory.engine.begin() as c:
        c.execute(
            text(
                "INSERT INTO documents (organization_id, project_id, original_filename,"
                " extension, content_type, size_bytes, sha256, storage_key, status, scan_result)"
                " VALUES (:a, :pb, 'x.pdf', '.pdf', 'application/pdf', 1,"
                " decode(repeat('00', 32), 'hex'), 'k2', 'available', 'clean')"
            ),
            {"a": two_orgs["a"], "pb": two_orgs["pb"]},
        )


def test_app_role_cannot_delete_documents(two_orgs, make_client, app_engine):
    _upload(make_client("admin@a.cl"), two_orgs["a"], two_orgs["pa"])
    with pytest.raises(ProgrammingError, match="permission denied"), app_engine.begin() as c:
        c.execute(
            text("SELECT set_config('app.current_org_id', :o, true)"), {"o": str(two_orgs["a"])}
        )
        c.execute(text("DELETE FROM documents"))
