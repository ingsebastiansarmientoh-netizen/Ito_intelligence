"""Carga y descarga de documentos de proyecto (DOC-01).

La carga recibe el archivo como cuerpo binario (`application/octet-stream`) y el nombre en el
parámetro `filename`. Así el servidor controla el tamaño mientras recibe los bytes y corta la
conexión al superar el límite, en vez de aceptar un formulario completo y validarlo después.

Flujo: autorización y proyecto visible → recepción con límite + SHA-256 → validación de tipo
por contenido → rechazo de duplicado por hash en el proyecto → almacenamiento → registro y
auditoría en la misma transacción. Si la base de datos falla, el objeto almacenado se borra.
"""

import hashlib
import os
import tempfile
import uuid
from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import anyio
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.requests import ClientDisconnect

from app.api.deps import NOT_FOUND, OrgContext, require
from app.core.config import get_settings
from app.core.db import get_db
from app.models import Project, User
from app.modules.audit import service as audit
from app.modules.documents.models import Document
from app.modules.documents.storage import get_storage
from app.modules.documents.validation import RejectedFile, detect_content_type, sanitize_filename
from app.modules.projects.router import get_visible_project
from app.modules.tenancy.permissions import P

router = APIRouter(prefix="/orgs/{org_id}/projects/{project_id}/documents", tags=["documents"])

CHUNK = 1024 * 1024

# (código, estado HTTP, mensaje, nombre de archivo) -> excepción ya auditada
Rejector = Callable[[str, int, str, str | None], HTTPException]


class DocumentOut(BaseModel):
    id: uuid.UUID
    original_filename: str
    content_type: str
    size_bytes: int
    sha256: str
    status: str
    scan_result: str
    uploaded_by: uuid.UUID | None
    uploaded_by_name: str | None
    created_at: datetime


def _out(doc: Document, uploader_name: str | None) -> DocumentOut:
    return DocumentOut(
        id=doc.id,
        original_filename=doc.original_filename,
        content_type=doc.content_type,
        size_bytes=doc.size_bytes,
        sha256=doc.sha256.hex(),
        status=doc.status,
        scan_result=doc.scan_result,
        uploaded_by=doc.uploaded_by,
        uploaded_by_name=uploader_name,
        created_at=doc.created_at,
    )


def _reject(
    db: Session,
    request: Request,
    ctx: OrgContext,
    project: Project,
    *,
    code: str,
    http_status: int,
    message: str,
    filename: str | None,
) -> HTTPException:
    audit.record(
        db,
        action="document.upload_rejected",
        outcome="failure",
        request=request,
        organization_id=ctx.org_id,
        actor_user_id=ctx.user.id,
        resource_type="project",
        resource_id=project.id,
        details={"reason": code, "filename": (filename or "")[:255]},
    )
    db.commit()
    return HTTPException(http_status, message)


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    project_id: uuid.UUID,
    request: Request,
    filename: str = Query(min_length=1, max_length=1000),
    ctx: OrgContext = Depends(require(P.DOCUMENT_UPLOAD)),
    db: Session = Depends(get_db),
) -> DocumentOut:
    settings = get_settings()
    limit = settings.document_max_bytes

    def load_project() -> Project:
        project = get_visible_project(db, ctx, project_id)
        db.commit()  # libera la conexión mientras se reciben los bytes
        return project

    project = await run_in_threadpool(load_project)

    def reject(code: str, http_status: int, message: str, name: str | None) -> HTTPException:
        return _reject(
            db,
            request,
            ctx,
            project,
            code=code,
            http_status=http_status,
            message=message,
            filename=name,
        )

    try:
        name = sanitize_filename(filename)
    except RejectedFile as exc:
        raise await run_in_threadpool(
            reject, exc.code, status.HTTP_422_UNPROCESSABLE_CONTENT, exc.message, filename
        ) from None

    too_large_msg = f"El archivo excede el tamaño máximo permitido ({limit} bytes)"
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > limit:
        raise await run_in_threadpool(
            reject, "too_large", status.HTTP_413_CONTENT_TOO_LARGE, too_large_msg, name.display
        )

    digest = hashlib.sha256()
    size = 0
    fd, raw_path = tempfile.mkstemp(prefix="ito-upload-")
    os.close(fd)
    tmp_path = anyio.Path(raw_path)
    try:
        too_large = False
        async with await anyio.open_file(raw_path, "wb") as tmp:
            try:
                async for chunk in request.stream():
                    size += len(chunk)
                    if size > limit:
                        too_large = True
                        break
                    digest.update(chunk)
                    await tmp.write(chunk)
            except ClientDisconnect:
                # El cliente (o un proxy intermedio) cortó la carga: no se guarda nada.
                raise await run_in_threadpool(
                    reject,
                    "interrupted",
                    status.HTTP_400_BAD_REQUEST,
                    "La carga se interrumpió antes de completarse",
                    name.display,
                ) from None
        if too_large:
            raise await run_in_threadpool(
                reject,
                "too_large",
                status.HTTP_413_CONTENT_TOO_LARGE,
                too_large_msg,
                name.display,
            )
        return await run_in_threadpool(
            _store,
            db,
            request,
            ctx,
            project,
            name.display,
            name.extension,
            Path(raw_path),
            size,
            digest.digest(),
            reject,
        )
    finally:
        await tmp_path.unlink(missing_ok=True)


def _store(
    db: Session,
    request: Request,
    ctx: OrgContext,
    project: Project,
    display_name: str,
    extension: str,
    tmp_path: Path,
    size: int,
    sha256: bytes,
    reject: Rejector,
) -> DocumentOut:
    if size == 0:
        raise reject(
            "empty", status.HTTP_422_UNPROCESSABLE_CONTENT, "El archivo está vacío", display_name
        )
    try:
        content_type = detect_content_type(tmp_path, extension)
    except RejectedFile as exc:
        raise reject(
            exc.code, status.HTTP_422_UNPROCESSABLE_CONTENT, exc.message, display_name
        ) from None

    duplicate = db.scalar(
        select(Document.id).where(
            Document.organization_id == ctx.org_id,
            Document.project_id == project.id,
            Document.sha256 == sha256,
        )
    )
    if duplicate is not None:
        raise reject(
            "duplicate",
            status.HTTP_409_CONFLICT,
            "Este archivo ya fue cargado en el proyecto (mismo contenido)",
            display_name,
        )

    scan_required = get_settings().document_scan_mode == "required"
    doc_id = uuid.uuid4()
    key = f"orgs/{ctx.org_id}/projects/{project.id}/documents/{doc_id}"
    storage = get_storage()
    storage.put(key, tmp_path)
    doc = Document(
        id=doc_id,
        organization_id=ctx.org_id,
        project_id=project.id,
        original_filename=display_name,
        extension=extension,
        content_type=content_type,
        size_bytes=size,
        sha256=sha256,
        storage_key=key,
        status="quarantined" if scan_required else "available",
        scan_result="pending" if scan_required else "not_scanned",
        uploaded_by=ctx.user.id,
    )
    try:
        db.add(doc)
        audit.record(
            db,
            action="document.uploaded",
            request=request,
            organization_id=ctx.org_id,
            actor_user_id=ctx.user.id,
            resource_type="document",
            resource_id=doc_id,
            details={
                "project_id": str(project.id),
                "filename": display_name,
                "sha256": sha256.hex(),
                "size_bytes": size,
                "status": doc.status,
            },
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        storage.delete(key)
        # Carrera: otra carga del mismo archivo se confirmó entre la verificación y el INSERT.
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Este archivo ya fue cargado en el proyecto (mismo contenido)",
        ) from None
    except BaseException:
        db.rollback()
        storage.delete(key)
        raise
    return _out(doc, ctx.user.full_name)


def _visible_document(
    db: Session, ctx: OrgContext, project_id: uuid.UUID, document_id: uuid.UUID
) -> tuple[Document, str | None]:
    project = get_visible_project(db, ctx, project_id)
    row = db.execute(
        select(Document, User.full_name)
        .outerjoin(User, User.id == Document.uploaded_by)
        .where(
            Document.id == document_id,
            Document.project_id == project.id,
            Document.organization_id == ctx.org_id,
        )
    ).first()
    if row is None:
        raise NOT_FOUND
    return row[0], row[1]


@router.get("", response_model=list[DocumentOut])
def list_documents(
    project_id: uuid.UUID,
    ctx: OrgContext = Depends(require(P.DOCUMENT_READ)),
    db: Session = Depends(get_db),
) -> list[DocumentOut]:
    project = get_visible_project(db, ctx, project_id)
    rows = db.execute(
        select(Document, User.full_name)
        .outerjoin(User, User.id == Document.uploaded_by)
        .where(Document.organization_id == ctx.org_id, Document.project_id == project.id)
        .order_by(Document.created_at.desc())
    ).all()
    return [_out(doc, name) for doc, name in rows]


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    ctx: OrgContext = Depends(require(P.DOCUMENT_READ)),
    db: Session = Depends(get_db),
) -> DocumentOut:
    doc, name = _visible_document(db, ctx, project_id, document_id)
    return _out(doc, name)


@router.get("/{document_id}/content")
def download_document(
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    request: Request,
    ctx: OrgContext = Depends(require(P.DOCUMENT_READ)),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    doc, _ = _visible_document(db, ctx, project_id, document_id)
    if doc.status != "available":
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "El documento está en cuarentena o fue rechazado y no se puede descargar",
        )
    audit.record(
        db,
        action="document.downloaded",
        request=request,
        organization_id=ctx.org_id,
        actor_user_id=ctx.user.id,
        resource_type="document",
        resource_id=doc.id,
    )
    db.commit()
    fh = get_storage().open(doc.storage_key)

    def body() -> Iterator[bytes]:
        with fh:
            while chunk := fh.read(CHUNK):
                yield chunk

    ascii_name = doc.original_filename.encode("ascii", "replace").decode().replace('"', "")
    return StreamingResponse(
        body(),
        media_type=doc.content_type,
        headers={
            "Content-Disposition": (
                f'attachment; filename="{ascii_name}"; '
                f"filename*=UTF-8''{quote(doc.original_filename)}"
            ),
            "Content-Length": str(doc.size_bytes),
            # El archivo es contenido no confiable: nunca se interpreta en el origen de la app.
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )
