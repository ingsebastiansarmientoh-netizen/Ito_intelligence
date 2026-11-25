def test_regular_user_cannot_access_saas_console_and_attempt_is_audited(factory, make_client):
    org = factory.org("Org", "org")
    uid = factory.user("admin@o.cl")
    factory.member(org, uid, "org_admin")  # incluso un administrador de organización
    client = make_client("admin@o.cl")
    assert client.get("/api/v1/platform/organizations").status_code == 403
    assert (
        client.post(
            "/api/v1/platform/organizations",
            json={"name": "X", "slug": "x", "admin_email": "a@x.cl", "admin_full_name": "A"},
        ).status_code
        == 403
    )
    assert ("platform.access_denied", "denied") in factory.audit_actions()


def test_platform_admin_sees_aggregates_but_not_client_content(factory, make_client):
    org = factory.org("Cliente", "cliente")
    u = factory.user("u@c.cl")
    factory.member(org, u, "ito")
    factory.project(org, "SECRET-01", "Nombre confidencial")
    factory.user("root@saas.cl", platform_admin=True)
    client = make_client("root@saas.cl")

    r = client.get("/api/v1/platform/organizations")
    assert r.status_code == 200
    [row] = r.json()
    assert row["member_count"] == 1 and row["project_count"] == 1
    assert "Nombre confidencial" not in r.text and "SECRET-01" not in r.text
    # El superadministrador no es miembro: no puede leer proyectos del cliente.
    assert client.get(f"/api/v1/orgs/{org}/projects").status_code == 404


def test_platform_admin_creates_org_with_first_admin_invitation(factory, make_client):
    factory.user("root@saas.cl", platform_admin=True)
    client = make_client("root@saas.cl")
    r = client.post(
        "/api/v1/platform/organizations",
        json={
            "name": "Inmobiliaria Sur",
            "slug": "inmobiliaria-sur",
            "admin_email": "jefe@sur.cl",
            "admin_full_name": "Jefe",
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert (
        client.post(
            "/api/v1/platform/organizations",
            json={
                "name": "Dup",
                "slug": "inmobiliaria-sur",
                "admin_email": "x@sur.cl",
                "admin_full_name": "X",
            },
        ).status_code
        == 409
    )

    anon = make_client()
    assert (
        anon.post(
            "/api/v1/auth/accept-invite",
            json={"token": body["admin_invitation_token"], "password": "clave-larga-segura-9"},
        ).status_code
        == 200
    )
    jefe = make_client("jefe@sur.cl", password="clave-larga-segura-9")
    r = jefe.post(
        f"/api/v1/orgs/{body['organization_id']}/projects", json={"code": "S-1", "name": "Edificio"}
    )
    assert r.status_code == 201
    assert ("platform.organization_created", "success") in factory.audit_actions()
    # Los eventos del tenant no aparecen en la auditoría de plataforma.
    platform_log = client.get("/api/v1/platform/audit-logs").json()
    assert all(e["action"] != "project.created" for e in platform_log)


def test_platform_admin_suspends_org_and_members_lose_access(factory, make_client):
    org = factory.org("Cliente", "cliente")
    u = factory.user("u@c.cl")
    factory.member(org, u, "org_admin")
    member = make_client("u@c.cl")
    assert member.get(f"/api/v1/orgs/{org}/projects").status_code == 200
    factory.user("root@saas.cl", platform_admin=True)
    root = make_client("root@saas.cl")
    assert (
        root.patch(f"/api/v1/platform/organizations/{org}", json={"status": "suspended"}).json()[
            "status"
        ]
        == "suspended"
    )
    assert member.get(f"/api/v1/orgs/{org}/projects").status_code == 404
