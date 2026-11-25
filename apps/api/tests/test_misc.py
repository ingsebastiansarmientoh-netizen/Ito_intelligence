from sqlalchemy import text

from app.modules.tenancy.permissions import SYSTEM_ROLES


def test_system_roles_in_db_match_code_catalog(owner_engine):
    with owner_engine.connect() as c:
        rows = c.execute(text("SELECT key, permissions FROM roles WHERE is_system")).all()
    db_roles = {k: set(p) for k, p in rows}
    code_roles = {k: {p.value for p in perms} for k, (_, perms) in SYSTEM_ROLES.items()}
    assert db_roles == code_roles


def test_health_endpoints(make_client):
    c = make_client()
    assert c.get("/api/v1/health/live").json() == {"status": "ok"}
    assert c.get("/api/v1/health/ready").status_code == 200


def test_security_headers_and_request_id(make_client):
    r = make_client().get("/api/v1/health/live", headers={"X-Request-ID": "abc123"})
    assert r.headers["X-Request-ID"] == "abc123"
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["Cache-Control"] == "no-store"
    r = make_client().get("/api/v1/health/live", headers={"X-Request-ID": "<script>"})
    assert r.headers["X-Request-ID"] != "<script>"


def test_audit_endpoint_visible_to_auditor_not_to_ito(factory, make_client):
    org = factory.org("Org", "org")
    for role in ("auditor", "ito"):
        factory.member(org, factory.user(f"{role}@o.cl"), role)
    assert make_client("auditor@o.cl").get(f"/api/v1/orgs/{org}/audit-logs").status_code == 200
    assert make_client("ito@o.cl").get(f"/api/v1/orgs/{org}/audit-logs").status_code == 403
