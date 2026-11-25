def _setup(factory):
    org = factory.org("Org", "org")
    users = {}
    for role in ("org_admin", "manager", "ito", "contractor", "auditor"):
        users[role] = factory.user(f"{role}@o.cl")
        factory.member(org, users[role], role)
    return org, users


def test_manager_creates_project_and_it_is_audited(factory, make_client):
    org, _users = _setup(factory)
    client = make_client("manager@o.cl")
    r = client.post(
        f"/api/v1/orgs/{org}/projects",
        json={
            "code": "HOSP-01",
            "name": "Hospital Regional",
            "start_date": "2026-01-10",
            "end_date": "2027-06-30",
        },
    )
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert client.get(f"/api/v1/orgs/{org}/projects/{pid}").json()["code"] == "HOSP-01"
    assert ("project.created", "success") in factory.audit_actions(org)


def test_duplicate_code_conflicts(factory, make_client):
    org, _ = _setup(factory)
    client = make_client("org_admin@o.cl")
    body = {"code": "P1", "name": "Uno"}
    assert client.post(f"/api/v1/orgs/{org}/projects", json=body).status_code == 201
    assert client.post(f"/api/v1/orgs/{org}/projects", json=body).status_code == 409


def test_invalid_dates_rejected(factory, make_client):
    org, _ = _setup(factory)
    client = make_client("org_admin@o.cl")
    r = client.post(
        f"/api/v1/orgs/{org}/projects",
        json={"code": "P1", "name": "Uno", "start_date": "2026-05-01", "end_date": "2026-01-01"},
    )
    assert r.status_code == 422


def test_roles_without_permission_cannot_create_and_denial_is_audited(factory, make_client):
    org, _ = _setup(factory)
    for role in ("ito", "contractor", "auditor"):
        client = make_client(f"{role}@o.cl")
        r = client.post(f"/api/v1/orgs/{org}/projects", json={"code": f"X{role}", "name": "X"})
        assert r.status_code == 403, role
    denied = [a for a in factory.audit_actions(org) if a == ("authz.denied", "denied")]
    assert len(denied) == 3


def test_ito_only_sees_assigned_projects(factory, make_client):
    org, users = _setup(factory)
    p1 = factory.project(org, "P1", "Asignado")
    factory.project(org, "P2", "No asignado")
    factory.project_member(org, p1, users["ito"])

    ito = make_client("ito@o.cl")
    assert [p["code"] for p in ito.get(f"/api/v1/orgs/{org}/projects").json()] == ["P1"]
    manager = make_client("manager@o.cl")
    assert len(manager.get(f"/api/v1/orgs/{org}/projects").json()) == 2


def test_ito_cannot_open_unassigned_project_by_id(factory, make_client):
    org, _ = _setup(factory)
    p2 = factory.project(org, "P2", "No asignado")
    ito = make_client("ito@o.cl")
    assert ito.get(f"/api/v1/orgs/{org}/projects/{p2}").status_code == 404


def test_manager_assigns_member_to_project(factory, make_client):
    org, users = _setup(factory)
    p1 = factory.project(org, "P1")
    manager = make_client("manager@o.cl")
    r = manager.post(
        f"/api/v1/orgs/{org}/projects/{p1}/members", json={"user_id": str(users["ito"])}
    )
    assert r.status_code == 201
    assert (
        manager.post(
            f"/api/v1/orgs/{org}/projects/{p1}/members", json={"user_id": str(users["ito"])}
        ).status_code
        == 409
    )
    ito = make_client("ito@o.cl")
    assert len(ito.get(f"/api/v1/orgs/{org}/projects").json()) == 1


def test_cannot_assign_user_from_another_org(factory, make_client):
    org, _ = _setup(factory)
    other = factory.org("Otra", "otra")
    outsider = factory.user("fuera@x.cl")
    factory.member(other, outsider, "ito")
    p1 = factory.project(org, "P1")
    manager = make_client("manager@o.cl")
    r = manager.post(f"/api/v1/orgs/{org}/projects/{p1}/members", json={"user_id": str(outsider)})
    assert r.status_code == 422


def test_dashboard_reports_real_counts_and_no_fake_indicators(factory, make_client):
    org, _ = _setup(factory)
    factory.project(org, "P1")
    client = make_client("manager@o.cl")
    d = client.get(f"/api/v1/orgs/{org}/dashboard").json()
    assert d["projects_total"] == 1
    assert d["projects_by_status"] == {"planning": 1}
    pending = [i for i in d["indicators"] if i["key"] != "projects_active"]
    assert pending and all(i["state"] == "not_implemented" and i["value"] is None for i in pending)


def test_contractor_has_no_dashboard(factory, make_client):
    org, _ = _setup(factory)
    client = make_client("contractor@o.cl")
    assert client.get(f"/api/v1/orgs/{org}/dashboard").status_code == 403
