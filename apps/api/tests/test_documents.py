"""DOC-01: carga de documentos con validación por contenido, hash, cuarentena y permisos."""

import hashlib
import io
import zipfile
from urllib.parse import quote

import pytest
from conftest import STORAGE_DIR

from app.core.config import Settings, get_settings

PDF = b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< >>\n%%EOF\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def _ooxml(parts: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in parts.items():
            zf.writestr(name, data)
    return buf.getvalue()


XLSX = _ooxml({"[Content_Types].xml": b"<Types/>", "xl/workbook.xml": b"<workbook/>"})
DOCX = _ooxml({"[Content_Types].xml": b"<Types/>", "word/document.xml": b"<document/>"})
XLSM_WITH_MACROS = _ooxml(
    {
        "[Content_Types].xml": b"<Types/>",
        "xl/workbook.xml": b"<workbook/>",
        "xl/vbaProject.bin": b"\x00macro",
    }
)


def _setup(factory, *, assign_ito: bool = True):
    org = factory.org("Org", "org")
    users = {}
    for role in ("org_admin", "manager", "ito", "site_admin", "contractor", "auditor"):
        users[role] = factory.user(f"{role}@o.cl")
        factory.member(org, users[role], role)
    project = factory.project(org, "P-001", "Hospital")
    other = factory.project(org, "P-002", "Colegio")
    for role in ("ito", "site_admin", "contractor"):
        if role != "ito" or assign_ito:
            factory.project_member(org, project, users[role])
    return org, project, other, users


def _url(org, project, name: str = "") -> str:
    base = f"/api/v1/orgs/{org}/projects/{project}/documents"
    return f"{base}?filename={quote(name)}" if name else base


def _upload(client, org, project, name: str, data: bytes):
    return client.post(
        _url(org, project, name),
        content=data,
        headers={"Content-Type": "application/octet-stream"},
    )


def test_upload_list_download_roundtrip_and_audit(factory, make_client):
    org, project, _, _ = _setup(factory)
    client = make_client("ito@o.cl")
    r = _upload(client, org, project, "Bases técnicas v2.pdf", PDF)
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["original_filename"] == "Bases técnicas v2.pdf"
    assert doc["content_type"] == "application/pdf"
    assert doc["size_bytes"] == len(PDF)
    assert doc["sha256"] == hashlib.sha256(PDF).hexdigest()
    assert (doc["status"], doc["scan_result"]) == ("available", "not_scanned")
    assert doc["uploaded_by_name"] == "ito"

    listed = client.get(_url(org, project)).json()
    assert [d["id"] for d in listed] == [doc["id"]]

    dl = client.get(f"{_url(org, project)}/{doc['id']}/content")
    assert dl.status_code == 200
    assert dl.content == PDF
    assert dl.headers["content-type"] == "application/pdf"
    assert dl.headers["content-disposition"].startswith("attachment;")
    assert "sandbox" in dl.headers["content-security-policy"]

    actions = factory.audit_actions(org)
    assert ("document.uploaded", "success") in actions
    assert ("document.downloaded", "success") in actions


def test_duplicate_content_in_same_project_is_rejected(factory, make_client):
    org, project, other, _ = _setup(factory)
    client = make_client("manager@o.cl")
    assert _upload(client, org, project, "a.pdf", PDF).status_code == 201
    r = _upload(client, org, project, "copia con otro nombre.pdf", PDF)
    assert r.status_code == 409
    assert ("document.upload_rejected", "failure") in factory.audit_actions(org)
    # El mismo archivo sí puede existir en otro proyecto.
    assert _upload(client, org, other, "a.pdf", PDF).status_code == 201


@pytest.mark.parametrize(
    ("name", "data", "status"),
    [
        ("programa.exe", b"MZ\x90\x00", 422),  # extensión no permitida
        ("sin_extension", PDF, 422),
        ("falso.pdf", PNG, 422),  # el contenido no coincide con la extensión
        ("foto.png", PDF, 422),
        ("planilla.xlsx", b"no es un zip", 422),
        ("planilla.xlsx", DOCX, 422),  # zip válido pero no es una planilla
        ("control.xlsm", XLSM_WITH_MACROS, 422),  # macros
        ("binario.txt", b"texto\x00con NUL", 422),
        (
            "xxe.xml",
            b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]><x>&e;</x>',
            422,
        ),
        ("vacio.pdf", b"", 422),
    ],
)
def test_disallowed_files_are_rejected(factory, make_client, name, data, status):
    org, project, _, _ = _setup(factory)
    client = make_client("org_admin@o.cl")
    r = _upload(client, org, project, name, data)
    assert r.status_code == status, r.text
    assert client.get(_url(org, project)).json() == []


@pytest.mark.parametrize(
    ("name", "data", "content_type"),
    [
        ("plano.png", PNG, "image/png"),
        ("foto.JPG", b"\xff\xd8\xff\xe0" + b"\x00" * 16, "image/jpeg"),
        (
            "Presupuesto.xlsx",
            XLSX,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ),
        (
            "Contrato.docx",
            DOCX,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ),
        ("itemizado.csv", "partida;cantidad\nExcavación;12,5\n".encode("cp1252"), "text/csv"),
        ("programa.xml", b'<?xml version="1.0"?><Project></Project>', "application/xml"),
    ],
)
def test_supported_types_are_accepted_by_content(factory, make_client, name, data, content_type):
    org, project, _, _ = _setup(factory)
    r = _upload(make_client("org_admin@o.cl"), org, project, name, data)
    assert r.status_code == 201, r.text
    assert r.json()["content_type"] == content_type


def test_zip_bomb_like_office_file_is_rejected(factory, make_client):
    org, project, _, _ = _setup(factory)
    bomb = _ooxml(
        {
            "[Content_Types].xml": b"<Types/>",
            "xl/workbook.xml": b"<workbook/>",
            "xl/huge.xml": b"0" * (5 * 1024 * 1024),  # razón de compresión >> 100
        }
    )
    r = _upload(make_client("org_admin@o.cl"), org, project, "bomba.xlsx", bomb)
    assert r.status_code == 422


def test_oversized_upload_is_rejected_with_413(factory, make_client, monkeypatch):
    org, project, _, _ = _setup(factory)
    monkeypatch.setattr(get_settings(), "document_max_bytes", 32)
    client = make_client("org_admin@o.cl")
    r = _upload(client, org, project, "grande.pdf", PDF)
    assert r.status_code == 413
    assert client.get(_url(org, project)).json() == []
    assert ("document.upload_rejected", "failure") in factory.audit_actions(org)


def test_path_traversal_in_filename_does_not_affect_storage(factory, make_client):
    org, project, _, _ = _setup(factory)
    r = _upload(make_client("org_admin@o.cl"), org, project, "../../../etc/passwd.pdf", PDF)
    assert r.status_code == 201
    assert r.json()["original_filename"] == "passwd.pdf"
    stored = [p for p in STORAGE_DIR.rglob("*") if p.is_file()]
    assert stored, "el archivo debe quedar en el almacenamiento"
    assert all(p.resolve().is_relative_to(STORAGE_DIR.resolve()) for p in stored)
    assert all("passwd" not in str(p) for p in stored)


def test_quarantine_blocks_download_when_scan_required(factory, make_client, monkeypatch):
    org, project, _, _ = _setup(factory)
    monkeypatch.setattr(get_settings(), "document_scan_mode", "required")
    client = make_client("org_admin@o.cl")
    r = _upload(client, org, project, "a.pdf", PDF)
    assert r.status_code == 201
    assert (r.json()["status"], r.json()["scan_result"]) == ("quarantined", "pending")
    assert client.get(f"{_url(org, project)}/{r.json()['id']}/content").status_code == 409


def test_scan_mode_none_is_forbidden_in_production():
    with pytest.raises(ValueError, match="SCAN_MODE"):
        Settings(
            environment="production",
            database_url="postgresql+psycopg://x:y@h/db",
            cookie_secure=True,
            document_scan_mode="none",
        )


def test_permissions_by_role(factory, make_client):
    org, project, _, _ = _setup(factory)
    # Contratista: ve el proyecto pero no tiene permisos documentales.
    contractor = make_client("contractor@o.cl")
    assert contractor.get(_url(org, project)).status_code == 403
    assert _upload(contractor, org, project, "a.pdf", PDF).status_code == 403
    # Auditor: lee todos los proyectos, pero no sube.
    auditor = make_client("auditor@o.cl")
    assert auditor.get(_url(org, project)).status_code == 200
    assert _upload(auditor, org, project, "a.pdf", PDF).status_code == 403
    # Administrador de obra asignado: sube.
    assert _upload(make_client("site_admin@o.cl"), org, project, "a.pdf", PDF).status_code == 201


def test_ito_cannot_see_documents_of_unassigned_project(factory, make_client):
    org, project, other, _ = _setup(factory)
    admin = make_client("org_admin@o.cl")
    doc_id = _upload(admin, org, other, "reservado.pdf", PDF).json()["id"]
    ito = make_client("ito@o.cl")
    assert ito.get(_url(org, other)).status_code == 404
    assert ito.get(f"{_url(org, other)}/{doc_id}/content").status_code == 404
    assert _upload(ito, org, other, "b.pdf", PDF + b"x").status_code == 404
    # Ni pidiendo el documento a través de un proyecto propio.
    assert ito.get(f"{_url(org, project)}/{doc_id}").status_code == 404


def test_upload_requires_csrf_header(factory, make_client):
    org, project, _, _ = _setup(factory)
    client = make_client("org_admin@o.cl")
    del client.headers["X-ITO-CSRF"]
    assert _upload(client, org, project, "a.pdf", PDF).status_code == 403
