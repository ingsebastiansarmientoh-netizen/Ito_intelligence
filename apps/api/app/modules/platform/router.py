"""Consola SaaS del superadministrador.

Principio: el superadministrador gestiona organizaciones y ve métricas agregadas, pero NO
accede al contenido de los clientes. Los conteos salen de una función SECURITY DEFINER que
solo devuelve números; no existe endpoint de plataforma que liste proyectos o documentos.
El acceso excepcional de soporte (temporal, autorizado y auditado) queda en backlog.
"""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import platform_admin
from app.core.db import get_db, set_tenant_context
from app.models import Organization, User
from app.modules.audit import service as audit
from app.modules.audit.router import AuditOut, query_audit
from app.modules.tenancy.router import create_invitation, resolve_role

router = APIRouter(prefix="/platform", tags=["platform"])


class OrgSummary(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    status: str
    created_at: datetime
    member_count: int
    project_count: int


class OrgCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=200)
    slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    admin_email: EmailStr
    admin_full_name: str = Field(min_length=1, max_length=200)


class OrgCreateOut(BaseModel):
    organization_id: uuid.UUID
    admin_invitation_token: str
    expires_at: datetime


class OrgStatusIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = Field(pattern="^(active|suspended)$")


@router.get("/organizations", response_model=list[OrgSummary])
def list_organizations(
    _: User = Depends(platform_admin), db: Session = Depends(get_db)
) -> list[OrgSummary]:
    stats = {
        r.organization_id: r
        for r in db.execute(text("SELECT * FROM platform_organization_stats()")).all()
    }
    orgs = db.scalars(select(Organization).order_by(Organization.created_at)).all()
    return [
        OrgSummary(
            id=o.id,
            name=o.name,
            slug=o.slug,
            status=o.status,
            created_at=o.created_at,
            member_count=stats[o.id].member_count if o.id in stats else 0,
            project_count=stats[o.id].project_count if o.id in stats else 0,
        )
        for o in orgs
    ]


@router.post("/organizations", response_model=OrgCreateOut, status_code=status.HTTP_201_CREATED)
def create_organization(
    body: OrgCreateIn,
    request: Request,
    admin: User = Depends(platform_admin),
    db: Session = Depends(get_db),
) -> OrgCreateOut:
    org = Organization(name=body.name.strip(), slug=body.slug)
    db.add(org)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "El identificador ya está en uso") from None
    # Evento de plataforma (organization_id NULL) registrado antes de entrar al contexto del tenant.
    audit.record(
        db,
        action="platform.organization_created",
        request=request,
        actor_user_id=admin.id,
        resource_type="organization",
        resource_id=org.id,
        details={"slug": org.slug},
    )
    db.flush()
    set_tenant_context(db, org_id=org.id)
    membership, token, expires = create_invitation(
        db,
        org_id=org.id,
        email=body.admin_email,
        full_name=body.admin_full_name,
        role=resolve_role(db, org.id, "org_admin"),
        invited_by=admin.id,
    )
    audit.record(
        db,
        action="member.invited",
        request=request,
        organization_id=org.id,
        actor_user_id=admin.id,
        resource_type="membership",
        resource_id=membership.id,
        details={"role": "org_admin", "via": "platform"},
    )
    db.commit()
    return OrgCreateOut(organization_id=org.id, admin_invitation_token=token, expires_at=expires)


@router.patch("/organizations/{org_id}", response_model=OrgSummary)
def set_organization_status(
    org_id: uuid.UUID,
    body: OrgStatusIn,
    request: Request,
    admin: User = Depends(platform_admin),
    db: Session = Depends(get_db),
) -> OrgSummary:
    org = db.get(Organization, org_id, with_for_update=True)
    if org is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Recurso no encontrado")
    before = org.status
    org.status = body.status
    audit.record(
        db,
        action="platform.organization_status_changed",
        request=request,
        actor_user_id=admin.id,
        resource_type="organization",
        resource_id=org.id,
        details={"before": before, "after": org.status},
    )
    db.commit()
    return next(o for o in list_organizations(admin, db) if o.id == org_id)


@router.get("/audit-logs", response_model=list[AuditOut])
def platform_audit(
    limit: int = Query(50, ge=1, le=200),
    before_id: int | None = Query(None, ge=1),
    _: User = Depends(platform_admin),
    db: Session = Depends(get_db),
) -> list[object]:
    """Solo eventos de plataforma (sin organización). No expone auditoría de los tenants."""
    return list(query_audit(db, None, limit, before_id))
