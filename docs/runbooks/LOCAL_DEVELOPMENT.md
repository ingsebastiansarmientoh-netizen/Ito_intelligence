# Ejecutar en macOS

Dos opciones. La **A** es la más simple; la **B** es la que se usó para verificar esta entrega.

## A. Docker Desktop (recomendado para probar)
Requisitos: Docker Desktop para Mac.
```bash
git clone <repo> && cd Ito_intelligence
cp .env.example .env        # edite TODAS las contraseñas (ITO_SEED_PASSWORD ≥ 12 caracteres)
docker compose up --build   # db → migrate → seed → api → web
```
Abra http://localhost:3000. Usuarios demo (contraseña = `ITO_SEED_PASSWORD`):

| Usuario | Rol |
|---|---|
| admin@andes.demo | Administrador de organización |
| jefa@andes.demo | Jefatura / Gerencia |
| ito@andes.demo | ITO (solo ve el proyecto asignado) |
| contratista@andes.demo | Contratista |
| auditor@andes.demo | Auditor |
| admin@pacifico.demo | Admin de otra organización (para probar aislamiento) |
| root@ito.demo | Superadministrador SaaS (consola `/platform`) |

Reiniciar desde cero: `docker compose down -v`.
> Nota: el flujo completo de Compose no pudo verificarse en el entorno donde se desarrolló
> (Docker sin DNS interno). Si falla, reporte el log de `docker compose logs migrate`.

## B. Nativo con Homebrew
```bash
brew install postgresql@16 python@3.13 node@22
brew services start postgresql@16
# Roles y base (ajuste contraseñas)
psql postgres <<'SQL'
CREATE ROLE ito_owner LOGIN PASSWORD 'owner-local';
CREATE ROLE ito_app LOGIN PASSWORD 'app-local' NOBYPASSRLS;
CREATE DATABASE ito OWNER ito_owner;
GRANT CONNECT ON DATABASE ito TO ito_app;
\c ito
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO ito_app;
ALTER SCHEMA public OWNER TO ito_owner;
SQL

cd apps/api
python3.13 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
export ITO_MIGRATION_DATABASE_URL=postgresql+psycopg://ito_owner:owner-local@localhost/ito
alembic upgrade head
ITO_ENVIRONMENT=development ITO_SEED_PASSWORD='elija-una-clave-larga' python -m scripts.seed_dev
ITO_DATABASE_URL=postgresql+psycopg://ito_app:app-local@localhost/ito \
  ITO_ENVIRONMENT=development ITO_COOKIE_SECURE=false \
  ITO_DOCUMENT_SCAN_MODE=none ITO_STORAGE_LOCAL_PATH=var/storage \
  uvicorn app.main:app --port 8000

# en otra terminal
cd apps/web && npm ci && npm run dev     # http://localhost:3000
```

## Pruebas
```bash
# Backend: necesita un rol superusuario para crear la BD de pruebas
export ITO_TEST_ADMIN_URL=postgresql+psycopg://$USER@localhost:5432/postgres
cd apps/api && pytest
# E2E (con api + web corriendo y datos demo)
cd apps/web && npx playwright install chromium && ITO_SEED_PASSWORD='...' npm run e2e
```
`ITO_DOCUMENT_SCAN_MODE=none` publica documentos sin escaneo antivirus (marcados así en la
interfaz) y, como `ITO_COOKIE_SECURE=false`, solo es válido en desarrollo; la aplicación lo rechaza en
staging/producción.
