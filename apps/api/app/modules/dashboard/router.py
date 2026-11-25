"""Dashboard inicial. Regla: ningún indicador ficticio. Los módulos aún no implementados se
reportan con estado explícito y valor nulo, nunca con números de ejemplo."""

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import OrgContext, require
from app.core.db import get_db
from app.modules.projects.router import visible_projects_query
from app.modules.tenancy.permissions import P

router = APIRouter(prefix="/orgs/{org_id}/dashboard", tags=["dashboard"])

IndicatorState = Literal[
    "ok",
    "no_data",
    "pending_sync",
    "stale_source",
    "not_evaluable",
    "requires_setup",
    "not_implemented",
]


class Indicator(BaseModel):
    key: str
    label: str
    state: IndicatorState
    value: float | int | None = None
    note: str | None = None


class DashboardOut(BaseModel):
    organization_name: str
    role_name: str
    projects_total: int
    projects_by_status: dict[str, int]
    indicators: list[Indicator]


# Indicadores de módulos futuros: se declaran para que la interfaz muestre su estado real.
_PENDING_MODULES: list[tuple[str, str, str]] = [
    ("physical_progress", "Avance real vs programado", "Fase 5 — importación de programación"),
    ("s_curve", "Curva S", "Fase 5"),
    ("budget_balance", "Saldo presupuestario", "Fase 3 — control presupuestario"),
    ("change_orders_pending", "NDC pendientes", "Fase 3"),
    ("payment_certificates_pending", "Estados de pago pendientes", "Fase 3"),
    ("observations_open", "Observaciones abiertas", "Inspección técnica"),
    ("emails_pending", "Correos pendientes", "Fase 4 — Outlook"),
    ("sources", "Estado de conexiones", "Fase 4 — SharePoint/Outlook"),
]


@router.get("", response_model=DashboardOut)
def get_dashboard(
    ctx: OrgContext = Depends(require(P.DASHBOARD_READ)), db: Session = Depends(get_db)
) -> DashboardOut:
    visible = visible_projects_query(ctx).subquery()
    rows = db.execute(select(visible.c.status, func.count()).group_by(visible.c.status)).all()
    by_status = {status: count for status, count in rows}
    total = sum(by_status.values())
    indicators = [
        Indicator(
            key="projects_active",
            label="Proyectos activos",
            state="ok",
            value=by_status.get("active", 0),
        ),
        *[
            Indicator(
                key=k,
                label=label,
                state="not_implemented",
                note=f"Módulo no implementado aún ({phase})",
            )
            for k, label, phase in _PENDING_MODULES
        ],
    ]
    return DashboardOut(
        organization_name=ctx.organization.name,
        role_name=ctx.membership.role.name,
        projects_total=total,
        projects_by_status=by_status,
        indicators=indicators,
    )
