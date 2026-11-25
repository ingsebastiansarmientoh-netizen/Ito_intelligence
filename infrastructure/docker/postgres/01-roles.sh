#!/bin/sh
# Crea los roles de base de datos separados (solo entorno local/docker):
#   ito_owner: dueño del esquema, ejecuta migraciones.
#   ito_app:   rol de la aplicación, sin ownership -> Row-Level Security siempre aplica.
set -eu
: "${ITO_OWNER_DB_PASSWORD:?Defina ITO_OWNER_DB_PASSWORD}"
: "${ITO_APP_DB_PASSWORD:?Defina ITO_APP_DB_PASSWORD}"
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres \
  -v owner_pw="$ITO_OWNER_DB_PASSWORD" -v app_pw="$ITO_APP_DB_PASSWORD" <<'SQL'
CREATE ROLE ito_owner LOGIN PASSWORD :'owner_pw';
CREATE ROLE ito_app LOGIN PASSWORD :'app_pw' NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
CREATE DATABASE ito OWNER ito_owner;
REVOKE ALL ON DATABASE ito FROM PUBLIC;
GRANT CONNECT ON DATABASE ito TO ito_app;
\c ito
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO ito_app;
ALTER SCHEMA public OWNER TO ito_owner;
SQL
