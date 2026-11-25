import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import OrgContext, require
from app.core.db import get_db
from app.models import AuditLog
from app.modules.tenancy.permissions import P

router = APIRouter(prefix="/orgs/{org_id}/audit-logs", tags=["audit"])


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    occurred_at: datetime
    actor_user_id: uuid.UUID | None
    action: str
    resource_type: str | None
    resource_id: str | None
    outcome: str
    details: dict[str, Any]


def query_audit(
    db: Session, org_id: uuid.UUID | None, limit: int, before_id: int | None
) -> list[AuditLog]:
    q = select(AuditLog).where(
        AuditLog.organization_id.is_(None) if org_id is None else AuditLog.organization_id == org_id
    )
    if before_id is not None:
        q = q.where(AuditLog.id < before_id)
    return list(db.scalars(q.order_by(AuditLog.id.desc()).limit(limit)))


@router.get("", response_model=list[AuditOut])
def list_audit(
    limit: int = Query(50, ge=1, le=200),
    before_id: int | None = Query(None, ge=1),
    ctx: OrgContext = Depends(require(P.AUDIT_READ)),
    db: Session = Depends(get_db),
) -> list[AuditLog]:
    return query_audit(db, ctx.org_id, limit, before_id)
