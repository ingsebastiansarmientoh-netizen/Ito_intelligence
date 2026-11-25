import uuid
from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import Select, exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import NOT_FOUND, OrgContext, require
from app.core.db import get_db
from app.models import Membership, Project, ProjectMember
from app.modules.audit import service as audit
from app.modules.tenancy.permissions import P

router = APIRouter(prefix="/orgs/{org_id}/projects", tags=["projects"])

ProjectStatus = Literal["planning", "active", "suspended", "closing", "closed"]


class ProjectIn(BaseModel):
    model_config = ConfigDict(extra="forbid")  # evita mass assignment (organization_id, etc.)
    code: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    client_name: str | None = Field(default=None, max_length=200)
    location: str | None = Field(default=None, max_length=200)
    status: ProjectStatus = "planning"
    start_date: date | None = None
    end_date: date | None = None

    @model_validator(mode="after")
    def _dates(self) -> "ProjectIn":
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("La fecha de término no puede ser anterior a la de inicio")
        return self


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    code: str
    name: str
    description: str | None
    client_name: str | None
    location: str | None
    status: str
    start_date: date | None
    end_date: date | None
    created_at: datetime


class ProjectMemberIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: uuid.UUID


def visible_projects_query(ctx: OrgContext) -> Select[Project]:
    q = select(Project).where(Project.organization_id == ctx.org_id)
    if not ctx.can(P.PROJECT_READ_ALL):
        q = q.where(
            exists().where(
                ProjectMember.project_id == Project.id, ProjectMember.user_id == ctx.user.id
            )
        )
    return q


def get_visible_project(db: Session, ctx: OrgContext, project_id: uuid.UUID) -> Project:
    project: Project | None = db.scalar(visible_projects_query(ctx).where(Project.id == project_id))
    if project is None:
        raise NOT_FOUND
    return project


@router.get("", response_model=list[ProjectOut])
def list_projects(
    ctx: OrgContext = Depends(require(P.PROJECT_READ)), db: Session = Depends(get_db)
) -> list[Project]:
    return list(db.scalars(visible_projects_query(ctx).order_by(Project.created_at.desc())))


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    body: ProjectIn,
    request: Request,
    ctx: OrgContext = Depends(require(P.PROJECT_CREATE)),
    db: Session = Depends(get_db),
) -> Project:
    project = Project(**body.model_dump(), organization_id=ctx.org_id, created_by=ctx.user.id)
    db.add(project)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Ya existe un proyecto con ese código"
        ) from None
    # El creador queda como miembro para que roles sin project:read_all lo sigan viendo.
    db.add(ProjectMember(organization_id=ctx.org_id, project_id=project.id, user_id=ctx.user.id))
    audit.record(
        db,
        action="project.created",
        request=request,
        organization_id=ctx.org_id,
        actor_user_id=ctx.user.id,
        resource_type="project",
        resource_id=project.id,
        details={"code": project.code},
    )
    db.commit()
    return project


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: uuid.UUID,
    ctx: OrgContext = Depends(require(P.PROJECT_READ)),
    db: Session = Depends(get_db),
) -> Project:
    return get_visible_project(db, ctx, project_id)


@router.post("/{project_id}/members", status_code=status.HTTP_201_CREATED)
def add_project_member(
    project_id: uuid.UUID,
    body: ProjectMemberIn,
    request: Request,
    ctx: OrgContext = Depends(require(P.PROJECT_MEMBER_MANAGE)),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    project = get_visible_project(db, ctx, project_id)
    is_member = db.scalar(
        select(
            exists().where(
                Membership.organization_id == ctx.org_id,
                Membership.user_id == body.user_id,
                Membership.status == "active",
            )
        )
    )
    if not is_member:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "El usuario no es miembro activo de la organización",
        )
    db.add(ProjectMember(organization_id=ctx.org_id, project_id=project.id, user_id=body.user_id))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "El usuario ya pertenece al proyecto"
        ) from None
    audit.record(
        db,
        action="project.member_added",
        request=request,
        organization_id=ctx.org_id,
        actor_user_id=ctx.user.id,
        resource_type="project",
        resource_id=project.id,
        details={"user_id": str(body.user_id)},
    )
    db.commit()
    return {"status": "ok"}
