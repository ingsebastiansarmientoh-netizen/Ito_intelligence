"""Datos SINTÉTICOS de desarrollo. No contiene información de clientes reales.

Uso:  ITO_ENVIRONMENT=development ITO_SEED_PASSWORD='...' \
      ITO_MIGRATION_DATABASE_URL=postgresql+psycopg://... python -m scripts.seed_dev

Se niega a ejecutarse fuera de development. Es idempotente: si ya existe la organización
demo, no hace nada.
"""

import os
import sys

from sqlalchemy import create_engine, text

from app.core.security import MIN_PASSWORD_LENGTH, hash_password

ORGS = [
    ("Constructora Andes (demo)", "constructora-andes-demo"),
    ("Inspecciones Pacífico (demo)", "inspecciones-pacifico-demo"),
]
USERS = [
    # email, nombre, org slug, rol
    ("admin@andes.demo", "Ana Admin", "constructora-andes-demo", "org_admin"),
    ("jefa@andes.demo", "Josefa Jefatura", "constructora-andes-demo", "manager"),
    ("ito@andes.demo", "Ignacio Inspector", "constructora-andes-demo", "ito"),
    ("contratista@andes.demo", "Carla Contratista", "constructora-andes-demo", "contractor"),
    ("auditor@andes.demo", "Arturo Auditor", "constructora-andes-demo", "auditor"),
    ("admin@pacifico.demo", "Pablo Admin", "inspecciones-pacifico-demo", "org_admin"),
]
PROJECTS = [
    (
        "constructora-andes-demo",
        "AND-001",
        "Edificio habitacional demo",
        "active",
        "ito@andes.demo",
    ),
    ("constructora-andes-demo", "AND-002", "Centro logístico demo", "planning", None),
    ("inspecciones-pacifico-demo", "PAC-001", "Hospital demo (otra organización)", "active", None),
]


def main() -> int:
    if os.environ.get("ITO_ENVIRONMENT") != "development":
        print("Rechazado: el seed solo se ejecuta con ITO_ENVIRONMENT=development")
        return 2
    password = os.environ.get("ITO_SEED_PASSWORD", "")
    if len(password) < MIN_PASSWORD_LENGTH:
        print(f"Defina ITO_SEED_PASSWORD (mínimo {MIN_PASSWORD_LENGTH} caracteres)")
        return 2
    url = os.environ["ITO_MIGRATION_DATABASE_URL"]
    pw_hash = hash_password(password)
    engine = create_engine(url)
    with engine.begin() as c:
        if c.scalar(text("SELECT 1 FROM organizations WHERE slug = :s"), {"s": ORGS[0][1]}):
            print("Datos demo ya existen; no se modifica nada.")
            return 0
        org_ids = {
            slug: c.scalar(
                text("INSERT INTO organizations (name, slug) VALUES (:n, :s) RETURNING id"),
                {"n": name, "s": slug},
            )
            for name, slug in ORGS
        }
        user_ids = {}
        for email, name, slug, role in USERS:
            uid = c.scalar(
                text(
                    "INSERT INTO users (email, full_name, password_hash) VALUES (:e, :n, :h)"
                    " ON CONFLICT (email) DO UPDATE SET full_name = EXCLUDED.full_name"
                    " RETURNING id"
                ),
                {"e": email, "n": name, "h": pw_hash},
            )
            user_ids[email] = uid
            c.execute(
                text(
                    "INSERT INTO memberships (organization_id, user_id, role_id)"
                    " SELECT :o, :u, id FROM roles WHERE key = :r AND is_system"
                ),
                {"o": org_ids[slug], "u": uid, "r": role},
            )
        c.execute(
            text(
                "INSERT INTO users (email, full_name, password_hash, is_platform_admin)"
                " VALUES ('root@ito.demo', 'Superadmin SaaS', :h, true)"
                " ON CONFLICT (email) DO NOTHING"
            ),
            {"h": pw_hash},
        )
        for slug, code, name, status, member in PROJECTS:
            pid = c.scalar(
                text(
                    "INSERT INTO projects (organization_id, code, name, status)"
                    " VALUES (:o, :c, :n, :s) RETURNING id"
                ),
                {"o": org_ids[slug], "c": code, "n": name, "s": status},
            )
            if member:
                c.execute(
                    text(
                        "INSERT INTO project_members (organization_id, project_id, user_id)"
                        " VALUES (:o, :p, :u)"
                    ),
                    {"o": org_ids[slug], "p": pid, "u": user_ids[member]},
                )
    print("Datos demo creados. Usuarios: " + ", ".join([u[0] for u in USERS] + ["root@ito.demo"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
