"""Dependencias de autenticación, contexto de organización y autorización.

Regla central: el contexto de organización NUNCA se toma del cliente sin verificar. El
`org_id` de la ruta solo se acepta si el usuario autenticado tiene una membresía activa en
una organización activa; si no, se responde 404 (no 403) para no revelar existencia.
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import Depends, HTTPException, Path, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db, set_tenant_context
from app.core.security import token_digest
from app.models import AuthSession, Membership, Organization, User
from app.modules.audit import service as audit
from app.modules.tenancy.permissions import P

NOT_FOUND = HTTPException(status.HTTP_404_NOT_FOUND, "Recurso no encontrado")


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(get_settings().session_cookie_name)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "No autenticado")
    row = db.execute(
        select(AuthSession, User)
        .join(User, User.id == AuthSession.user_id)
        .where(
            AuthSession.token_hash == token_digest(token),
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > datetime.now(UTC),
            User.is_active.is_(True),
        )
    ).first()
    if row is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sesión inválida o expirada")
    auth_session, user = row
    request.state.auth_session_id = auth_session.id
    set_tenant_context(db, user_id=user.id)
    return user


@dataclass(frozen=True)
class OrgContext:
    user: User
    organization: Organization
    membership: Membership
    permissions: frozenset[str]

    @property
    def org_id(self) -> uuid.UUID:
        return self.organization.id

    def can(self, perm: P) -> bool:
        return perm.value in self.permissions


def org_context(
    org_id: uuid.UUID = Path(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> OrgContext:
    row = db.execute(
        select(Membership, Organization)
        .join(Organization, Organization.id == Membership.organization_id)
        .where(
            Membership.organization_id == org_id,
            Membership.user_id == user.id,
            Membership.status == "active",
            Organization.status == "active",
        )
    ).first()
    if row is None:
        raise NOT_FOUND
    membership, organization = row
    set_tenant_context(db, org_id=organization.id)
    return OrgContext(user, organization, membership, frozenset(membership.role.permissions))


def require(perm: P) -> Callable[..., OrgContext]:
    def checker(
        request: Request, ctx: OrgContext = Depends(org_context), db: Session = Depends(get_db)
    ) -> OrgContext:
        if not ctx.can(perm):
            audit.record(
                db,
                action="authz.denied",
                outcome="denied",
                request=request,
                organization_id=ctx.org_id,
                actor_user_id=ctx.user.id,
                details={"permission": perm.value, "path": request.url.path},
            )
            db.commit()
            raise HTTPException(status.HTTP_403_FORBIDDEN, "No tiene permisos para esta acción")
        return ctx

    return checker


def platform_admin(
    request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> User:
    if not user.is_platform_admin:
        audit.record(
            db,
            action="platform.access_denied",
            outcome="denied",
            request=request,
            actor_user_id=user.id,
            details={"path": request.url.path},
        )
        db.commit()
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acceso restringido")
    return user
