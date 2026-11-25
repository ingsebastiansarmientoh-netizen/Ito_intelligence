from conftest import PASSWORD


def test_admin_invites_member_who_accepts_and_logs_in(factory, make_client):
    org = factory.org("Org", "org")
    admin = factory.user("admin@o.cl")
    factory.member(org, admin, "org_admin")
    client = make_client("admin@o.cl")

    r = client.post(
        f"/api/v1/orgs/{org}/members",
        json={"email": "Nuevo@O.cl", "full_name": "Nuevo ITO", "role_key": "ito"},
    )
    assert r.status_code == 201, r.text
    token = r.json()["invitation_token"]

    anon = make_client()
    # Antes de aceptar no puede iniciar sesión (no tiene contraseña).
    assert (
        anon.post(
            "/api/v1/auth/login", json={"email": "nuevo@o.cl", "password": PASSWORD}
        ).status_code
        == 401
    )
    assert (
        anon.post(
            "/api/v1/auth/accept-invite", json={"token": token, "password": "otra-clave-larga-123"}
        ).status_code
        == 200
    )
    # El token es de un solo uso.
    assert (
        anon.post(
            "/api/v1/auth/accept-invite", json={"token": token, "password": "otra-clave-larga-123"}
        ).status_code
        == 400
    )

    new = make_client("nuevo@o.cl", password="otra-clave-larga-123")
    me = new.get("/api/v1/auth/me").json()
    assert me["memberships"][0]["role_key"] == "ito"
    assert ("invitation.accepted", "success") in factory.audit_actions(org)


def test_short_password_rejected_on_accept(factory, make_client):
    org = factory.org("Org", "org")
    admin = factory.user("admin@o.cl")
    factory.member(org, admin, "org_admin")
    client = make_client("admin@o.cl")
    token = client.post(
        f"/api/v1/orgs/{org}/members", json={"email": "n@o.cl", "full_name": "N", "role_key": "ito"}
    ).json()["invitation_token"]
    r = make_client().post("/api/v1/auth/accept-invite", json={"token": token, "password": "corta"})
    assert r.status_code == 422


def test_existing_user_must_prove_identity_to_accept(factory, make_client):
    a = factory.org("A", "a")
    b = factory.org("B", "b")
    admin_b = factory.user("admin@b.cl")
    factory.member(b, admin_b, "org_admin")
    existing = factory.user("existe@a.cl")
    factory.member(a, existing, "ito")
    token = (
        make_client("admin@b.cl")
        .post(
            f"/api/v1/orgs/{b}/members",
            json={"email": "existe@a.cl", "full_name": "E", "role_key": "ito"},
        )
        .json()["invitation_token"]
    )
    anon = make_client()
    assert (
        anon.post(
            "/api/v1/auth/accept-invite", json={"token": token, "password": "no-es-su-clave-123"}
        ).status_code
        == 400
    )
    assert (
        anon.post(
            "/api/v1/auth/accept-invite", json={"token": token, "password": PASSWORD}
        ).status_code
        == 200
    )


def test_non_admin_cannot_invite(factory, make_client):
    org = factory.org("Org", "org")
    m = factory.user("manager@o.cl")
    factory.member(org, m, "manager")
    r = make_client("manager@o.cl").post(
        f"/api/v1/orgs/{org}/members",
        json={"email": "x@o.cl", "full_name": "X", "role_key": "org_admin"},
    )
    assert r.status_code == 403


def test_last_admin_cannot_be_demoted_or_suspended(factory, make_client):
    org = factory.org("Org", "org")
    admin = factory.user("admin@o.cl")
    mid = factory.member(org, admin, "org_admin")
    client = make_client("admin@o.cl")
    assert (
        client.patch(f"/api/v1/orgs/{org}/members/{mid}", json={"role_key": "ito"}).status_code
        == 409
    )
    assert (
        client.patch(f"/api/v1/orgs/{org}/members/{mid}", json={"status": "suspended"}).status_code
        == 409
    )


def test_suspended_member_loses_access_immediately(factory, make_client):
    org = factory.org("Org", "org")
    admin = factory.user("admin@o.cl")
    factory.member(org, admin, "org_admin")
    ito = factory.user("ito@o.cl")
    mid = factory.member(org, ito, "ito")
    ito_client = make_client("ito@o.cl")
    assert ito_client.get(f"/api/v1/orgs/{org}/projects").status_code == 200
    r = make_client("admin@o.cl").patch(
        f"/api/v1/orgs/{org}/members/{mid}", json={"status": "suspended"}
    )
    assert r.status_code == 200
    assert ito_client.get(f"/api/v1/orgs/{org}/projects").status_code == 404


def test_unknown_role_rejected(factory, make_client):
    org = factory.org("Org", "org")
    admin = factory.user("admin@o.cl")
    factory.member(org, admin, "org_admin")
    r = make_client("admin@o.cl").post(
        f"/api/v1/orgs/{org}/members",
        json={"email": "x@o.cl", "full_name": "X", "role_key": "dios"},
    )
    assert r.status_code == 422
