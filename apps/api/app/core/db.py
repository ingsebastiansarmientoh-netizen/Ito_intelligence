"""Motor de base de datos y propagación del contexto de tenant hacia PostgreSQL.

Defensa en profundidad: además de los filtros en la capa de aplicación, cada transacción
fija `app.current_org_id` y `app.current_user_id` (SET LOCAL vía set_config). Las políticas
Row-Level Security de PostgreSQL usan esos valores. La aplicación se conecta con un rol que
no es owner de las tablas, por lo que RLS se aplica siempre.
"""

import uuid
from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.engine import Connection
from sqlalchemy.orm import DeclarativeBase, Session, SessionTransaction, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()
    return create_engine(
        settings.database_url.get_secret_value(),
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=10,
        connect_args={"options": "-c statement_timeout=15000"},
    )


@lru_cache
def get_sessionmaker() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), expire_on_commit=False, autoflush=False)


def _apply_context(session: Session, connection: Connection) -> None:
    org_id = session.info.get("org_id")
    user_id = session.info.get("user_id")
    connection.execute(
        text(
            "SELECT set_config('app.current_org_id', :org, true),"
            " set_config('app.current_user_id', :usr, true)"
        ),
        {"org": str(org_id) if org_id else "", "usr": str(user_id) if user_id else ""},
    )


@event.listens_for(Session, "after_begin")
def _on_begin(session: Session, transaction: SessionTransaction, connection: Connection) -> None:
    _apply_context(session, connection)


def set_tenant_context(
    session: Session, *, org_id: uuid.UUID | None = None, user_id: uuid.UUID | None = None
) -> None:
    """Fija el contexto para la transacción actual y las siguientes de esta sesión."""
    if org_id is not None:
        session.info["org_id"] = org_id
    if user_id is not None:
        session.info["user_id"] = user_id
    if session.in_transaction():
        _apply_context(session, session.connection())


def get_db() -> Iterator[Session]:
    session = get_sessionmaker()()
    try:
        yield session
    finally:
        session.close()
