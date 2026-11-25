"""Registro de auditoría. Se escribe en la misma transacción que la acción auditada, de modo
que una acción confirmada siempre tiene su registro (y una revertida no deja registro falso).
Los intentos denegados se confirman de forma explícita por el llamador."""

import ipaddress
import uuid
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from app.models import AuditLog


def _valid_ip(value: str | None) -> str | None:
    # La IP real tras un balanceador requiere configurar proxies de confianza
    # (uvicorn --forwarded-allow-ips). Nunca se confía en X-Forwarded-For sin esa lista.
    if not value:
        return None
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        return None


def client_meta(request: Request | None) -> dict[str, str | None]:
    if request is None:
        return {"ip": None, "user_agent": None, "request_id": None}
    return {
        "ip": _valid_ip(request.client.host if request.client else None),
        "user_agent": (request.headers.get("user-agent") or "")[:400] or None,
        "request_id": getattr(request.state, "request_id", None),
    }


def record(
    db: Session,
    *,
    action: str,
    outcome: str = "success",
    request: Request | None = None,
    organization_id: uuid.UUID | None = None,
    actor_user_id: uuid.UUID | None = None,
    resource_type: str | None = None,
    resource_id: str | uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditLog(
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action=action,
            outcome=outcome,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id else None,
            details=details or {},
            **client_meta(request),
        )
    )
