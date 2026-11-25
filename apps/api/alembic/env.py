import os

from sqlalchemy import create_engine, pool

from alembic import context

url = os.environ.get("ITO_MIGRATION_DATABASE_URL")
if not url:
    raise RuntimeError("Defina ITO_MIGRATION_DATABASE_URL (rol owner del esquema)")


def run_migrations_online() -> None:
    engine = create_engine(url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(
            connection=connection, target_metadata=None, transaction_per_migration=True
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise RuntimeError("Modo offline no soportado")
run_migrations_online()
