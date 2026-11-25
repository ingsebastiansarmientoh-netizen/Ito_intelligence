"""Gestión de miembros de la organización e invitaciones."""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import NOT_FOUND, OrgContext, require
from app.core.config import get_settings
from app.core.db import get_db
from app.core.security import new_opaque_token, token_digest
from app.models import Invitation, Membership, Organization, Role, User
from app.modules.audit import service as audit
from app.modules.tenancy.permissions import P

router = APIRouter(prefix="/orgs/{org_id}/members", tags=["members"])


class MemberOut(BaseModel):
    membership_id: uuid.UUID
    user_id: uuid.UUID
    email: str
    full_name: str
    role_key: str
    role_name: str
    status: str


class InviteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=200)
    role_key: str = Field(min_length=1, max_length=60)


class InviteOut(BaseModel):
    membership_id: uuid.UUID
    invitation_token: str = Field(
        description="Se entrega UNA vez. En producción se enviará por correo, no por la API."
    )
    expires_at: datetime


class MemberUpdateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role_key: str | None = None
    status: str | None = Field(default=None, pattern="^(active|suspended)$")


def resolve_role(db: Session, org_id: uuid.UUID, role_key: str) -> Role:
    role = db.scalar(
        select(Role).where(
            Role.key == role_key,
            or_(Role.organization_id.is_(None), Role.organization_id == org_id),
        )
    )
    if role is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Rol inexistente")
    return role


def _to_out(m: Membership) -> MemberOut:
    return MemberOut(
        membership_id=m.id,
        user_id=m.user_id,
        email=m.user.email,
        full_name=m.user.full_name,
        role_key=m.role.key,
        role_name=m.role.name,
        status=m.status,
    )


@router.get("", response_model=list[MemberOut])
def list_members(
    ctx: OrgContext = Depends(require(P.MEMBER_READ)), db: Session = Depends(get_db)
) -> list[MemberOut]:
    rows = db.scalars(
        select(Membership)
        .where(Membership.organization_id == ctx.org_id)
        .order_by(Membership.created_at)
    ).unique()
    return [_to_out(m) for m in rows]


def create_invitation(
    db: Session,
    *,
    org_id: uuid.UUID,
    email: str,
    full_name: str,
    role: Role,
    invited_by: uuid.UUID | None,
) -> tuple[Membership, str, datetime]:
    email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, full_name=full_name.strip())
        db.add(user)
        db.flush()
    existing = db.scalar(
        select(Membership).where(
            Membership.organization_id == org_id, Membership.user_id == user.id
        )
    )
    if existing is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "El usuario ya pertenece a la organización")
    membership = Membership(
        organization_id=org_id, user_id=user.id, role_id=role.id, status="invited"
    )
    db.add(membership)
    token = new_opaque_token()
    expires = datetime.now(UTC) + timedelta(hours=get_settings().invitation_ttl_hours)
    db.add(
        Invitation(
            organization_id=org_id,
            user_id=user.id,
            token_hash=token_digest(token),
            created_by=invited_by,
            expires_at=expires,
        )
    )
    db.flush()
    return membership, token, expires


@router.post("", response_model=InviteOut, status_code=status.HTTP_201_CREATED)
def invite_member(
    body: InviteIn,
    request: Request,
    ctx: OrgContext = Depends(require(P.MEMBER_MANAGE)),
    db: Session = Depends(get_db),
) -> InviteOut:
    role = resolve_role(db, ctx.org_id, body.role_key)
    membership, token, expires = create_invitation(
        db,
        org_id=ctx.org_id,
        email=body.email,
        full_name=body.full_name,
        role=role,
        invited_by=ctx.user.id,
    )
    audit.record(
        db,
        action="member.invited",
        request=request,
        organization_id=ctx.org_id,
        actor_user_id=ctx.user.id,
        resource_type="membership",
        resource_id=membership.id,
        details={"role": role.key},
    )
    db.commit()
    return InviteOut(membership_id=membership.id, invitation_token=token, expires_at=expires)


@router.patch("/{membership_id}", response_model=MemberOut)
def update_member(
    membership_id: uuid.UUID,
    body: MemberUpdateIn,
    request: Request,
    ctx: OrgContext = Depends(require(P.MEMBER_MANAGE)),
    db: Session = Depends(get_db),
) -> MemberOut:
    # Serializa los cambios de membresía por organización (evita que dos administradores se
    # degraden mutuamente en paralelo y la organización quede sin administrador).
    db.execute(select(Organization.id).where(Organization.id == ctx.org_id).with_for_update())
    m = db.scalar(
        select(Membership)
        .where(Membership.id == membership_id, Membership.organization_id == ctx.org_id)
        .with_for_update(of=Membership)
    )
    if m is None:
        raise NOT_FOUND
    before = {"role": m.role.key, "status": m.status}
    if body.role_key is not None:
        m.role_id = resolve_role(db, ctx.org_id, body.role_key).id
    if body.status is not None:
        m.status = body.status
    db.flush()
    db.refresh(m)

    # Invariante: la organización nunca queda sin un administrador activo.
    admins = db.scalar(
        select(func.count())
        .select_from(Membership)
        .join(Role, Role.id == Membership.role_id)
        .where(
            Membership.organization_id == ctx.org_id,
            Membership.status == "active",
            Role.key == "org_admin",
        )
    )
    if not admins:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "La organización debe conservar al menos un administrador activo",
        )

    audit.record(
        db,
        action="member.updated",
        request=request,
        organization_id=ctx.org_id,
        actor_user_id=ctx.user.id,
        resource_type="membership",
        resource_id=m.id,
        details={"before": before, "after": {"role": m.role.key, "status": m.status}},
    )
    db.commit()
    return _to_out(m)
