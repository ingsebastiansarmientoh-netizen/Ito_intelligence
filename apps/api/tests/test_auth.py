from conftest import PASSWORD


def test_login_me_logout_flow(factory, make_client):
    org = factory.org("Constructora A", "constructora-a")
    uid = factory.user("ito@a.cl")
    factory.member(org, uid, "ito")
    client = make_client("ito@a.cl")

    me = client.get("/api/v1/auth/me").json()
    assert me["email"] == "ito@a.cl"
    assert [m["organization_slug"] for m in me["memberships"]] == ["constructora-a"]
    assert "project:create" not in me["memberships"][0]["permissions"]

    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401


def test_session_token_is_not_stored_in_clear(factory, make_client, owner_engine):
    from sqlalchemy import text

    factory.user("u@a.cl")
    client = make_client("u@a.cl")
    token = client.cookies["ito_session"]
    with owner_engine.connect() as c:
        stored = c.scalar(text("SELECT token_hash FROM auth_sessions"))
    assert token.encode() != bytes(stored)
    assert len(bytes(stored)) == 32  # SHA-256


def test_wrong_password_and_unknown_user_give_same_error(factory, make_client):
    factory.user("u@a.cl")
    client = make_client()
    r1 = client.post("/api/v1/auth/login", json={"email": "u@a.cl", "password": "x"})
    r2 = client.post("/api/v1/auth/login", json={"email": "nadie@a.cl", "password": "x"})
    assert r1.status_code == r2.status_code == 401
    assert r1.json() == r2.json()


def test_login_is_rate_limited_after_repeated_failures(factory, make_client):
    factory.user("u@a.cl")
    client = make_client()
    for _ in range(5):
        assert (
            client.post(
                "/api/v1/auth/login", json={"email": "u@a.cl", "password": "malo"}
            ).status_code
            == 401
        )
    # Incluso con la contraseña correcta, la cuenta queda bloqueada temporalmente.
    r = client.post("/api/v1/auth/login", json={"email": "U@A.cl", "password": PASSWORD})
    assert r.status_code == 429
    assert ("auth.login", "denied") in factory.audit_actions()


def test_inactive_user_cannot_login(factory, make_client, owner_engine):
    from sqlalchemy import text

    factory.user("u@a.cl")
    with owner_engine.begin() as c:
        c.execute(text("UPDATE users SET is_active = false"))
    client = make_client()
    r = client.post("/api/v1/auth/login", json={"email": "u@a.cl", "password": PASSWORD})
    assert r.status_code == 401


def test_unsafe_requests_require_csrf_token(factory, make_client):
    factory.user("u@a.cl")
    client = make_client("u@a.cl")
    del client.headers["X-ITO-CSRF"]
    assert client.post("/api/v1/auth/logout").status_code == 403
    client.headers["X-ITO-CSRF"] = "otro-valor"
    assert client.post("/api/v1/auth/logout").status_code == 403


def test_unauthenticated_access_is_rejected(make_client, factory):
    org = factory.org()
    client = make_client()
    assert client.get(f"/api/v1/orgs/{org}/projects").status_code == 401
    assert client.get("/api/v1/platform/organizations").status_code == 401


def test_session_cookie_flags(factory, make_client):
    factory.user("u@a.cl")
    client = make_client()
    r = client.post("/api/v1/auth/login", json={"email": "u@a.cl", "password": PASSWORD})
    cookie = next(h for h in r.headers.get_list("set-cookie") if h.startswith("ito_session="))
    assert "HttpOnly" in cookie
    assert "samesite=lax" in cookie.lower()
