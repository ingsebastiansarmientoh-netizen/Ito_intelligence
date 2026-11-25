"""Autenticación inicial con sesiones de servidor opacas.

Decisión (ADR-0004): mecanismo local con Argon2id + sesión opaca revocable en base de datos
para desarrollo y piloto. El acceso comercial se hará mediante OIDC (Entra ID / External ID)
sustituyendo el emisor de identidad, no el modelo de sesión ni de autorización.
"""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.config import get_settings
from app.core.db import get_db, set_tenant_context
from app.core.security import (
    MIN_PASSWORD_LENGTH,
    email_fingerprint,
    hash_password,
    new_opaque_token,
    token_digest,
    verify_password,
)
from app.models import AuditLog, AuthSession, Invitation, Membership, Organization, User
from app.modules.audit import service as audit

router = APIRouter(prefix="/auth", tags=["auth"])

INVALID_CREDENTIALS = HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciales inválidas")


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class MembershipOut(BaseModel):
    organization_id: str
    organization_name: str
    organization_slug: str
    role_key: str
    role_name: str
    permissions: list[str]


class MeOut(BaseModel):
    id: str
    email: str
    full_name: str
    is_platform_admin: bool
    memberships: list[MembershipOut]


class AcceptInviteIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=256)


def _set_csrf_cookie(response: Response) -> str:
    s = get_settings()
    token = new_opaque_token()
    # No HttpOnly a propósito: el frontend debe leerlo y reenviarlo en la cabecera (double submit).
    response.set_cookie(
        s.csrf_cookie_name,
        token,
        httponly=False,
        secure=s.cookie_secure,
        samesite="strict",
        path="/",
    )
    return token


@router.get("/csrf")
def issue_csrf(response: Response) -> dict[str, str]:
    _set_csrf_cookie(response)
    return {"status": "ok"}


def _recent_failures(db: Session, email_fp: str) -> int:
    s = get_settings()
    since = datetime.now(UTC) - timedelta(minutes=s.login_window_minutes)
    return (
        db.scalar(
            select(func.count())
            .select_from(AuditLog)
            .where(
                AuditLog.action == "auth.login",
                AuditLog.outcome == "failure",
                AuditLog.details["email_fp"].astext == email_fp,
                AuditLog.occurred_at > since,
            )
        )
        or 0
    )


@router.post("/login")
def login(
    body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)
) -> dict[str, str]:
    s = get_settings()
    email = body.email.strip().lower()
    fp = email_fingerprint(email)

    if _recent_failures(db, fp) >= s.login_max_failures:
        audit.record(
            db,
            action="auth.login",
            outcome="denied",
            request=request,
            details={"email_fp": fp, "reason": "rate_limited"},
        )
        db.commit()
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Demasiados intentos fallidos. Intente más tarde."
        )

    user = db.scalar(select(User).where(User.email == email))
    ok = verify_password(user.password_hash if user else None, body.password)
    if not ok or user is None or not user.is_active:
        audit.record(
            db,
            action="auth.login",
            outcome="failure",
            request=request,
            actor_user_id=user.id if user else None,
            details={"email_fp": fp},
        )
        db.commit()
        raise INVALID_CREDENTIALS

    token = new_opaque_token()
    meta = audit.client_meta(request)
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=token_digest(token),
            expires_at=datetime.now(UTC) + timedelta(hours=s.session_ttl_hours),
            ip=meta["ip"],
            user_agent=meta["user_agent"],
        )
    )
    user.last_login_at = datetime.now(UTC)
    audit.record(db, action="auth.login", request=request, actor_user_id=user.id)
    db.commit()

    response.set_cookie(
        s.session_cookie_name,
        token,
        httponly=True,
        secure=s.cookie_secure,
        samesite="lax",
        max_age=s.session_ttl_hours * 3600,
        path="/",
    )
    _set_csrf_cookie(response)  # rotación del token CSRF al cambiar de privilegio
    return {"status": "ok"}


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    db.execute(
        update(AuthSession)
        .where(AuthSession.id == request.state.auth_session_id)
        .values(revoked_at=datetime.now(UTC))
    )
    audit.record(db, action="auth.logout", request=request, actor_user_id=user.id)
    db.commit()
    response.delete_cookie(get_settings().session_cookie_name, path="/")
    return {"status": "ok"}


@router.get("/me", response_model=MeOut)
def me(user: User = Depends(current_user), db: Session = Depends(get_db)) -> MeOut:
    rows = db.execute(
        select(Membership, Organization)
        .join(Organization, Organization.id == Membership.organization_id)
        .where(
            Membership.user_id == user.id,
            Membership.status == "active",
            Organization.status == "active",
        )
        .order_by(Organization.name)
    ).all()
    return MeOut(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        is_platform_admin=user.is_platform_admin,
        memberships=[
            MembershipOut(
                organization_id=str(o.id),
                organization_name=o.name,
                organization_slug=o.slug,
                role_key=m.role.key,
                role_name=m.role.name,
                permissions=sorted(m.role.permissions),
            )
            for m, o in rows
        ],
    )


@router.post("/accept-invite")
def accept_invite(
    body: AcceptInviteIn, request: Request, db: Session = Depends(get_db)
) -> dict[str, str]:
    inv = db.scalar(
        select(Invitation)
        .where(
            Invitation.token_hash == token_digest(body.token),
            Invitation.accepted_at.is_(None),
            Invitation.expires_at > datetime.now(UTC),
        )
        .with_for_update()
    )
    if inv is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invitación inválida o expirada")
    user = db.get(User, inv.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invitación inválida o expirada")

    set_tenant_context(db, org_id=inv.organization_id, user_id=user.id)
    if user.password_hash is None:
        user.password_hash = hash_password(body.password)
    elif not verify_password(user.password_hash, body.password):
        # Usuario existente invitado a otra organización: debe demostrar su identidad.
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invitación inválida o expirada")
    inv.accepted_at = datetime.now(UTC)
    db.execute(
        update(Membership)
        .where(
            Membership.organization_id == inv.organization_id,
            Membership.user_id == user.id,
            Membership.status == "invited",
        )
        .values(status="active")
    )
    audit.record(
        db,
        action="invitation.accepted",
        request=request,
        organization_id=inv.organization_id,
        actor_user_id=user.id,
        resource_type="invitation",
        resource_id=inv.id,
    )
    db.commit()
    return {"status": "ok"}
