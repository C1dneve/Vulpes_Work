#!/bin/sh
set -eu
: "${VULPES_RUNTIME_PASSWORD:?VULPES_RUNTIME_PASSWORD is required}"
: "${VULPES_WORKER_PASSWORD:?VULPES_WORKER_PASSWORD is required}"
psql -v ON_ERROR_STOP=1 \
  -v runtime_password="$VULPES_RUNTIME_PASSWORD" \
  -v worker_password="$VULPES_WORKER_PASSWORD" \
  -v db_name="$POSTGRES_DB" \
  --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'vulpes_runtime') THEN
    CREATE ROLE vulpes_runtime LOGIN;
  END IF;
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'vulpes_worker') THEN
    CREATE ROLE vulpes_worker LOGIN;
  END IF;
END $$;
ALTER ROLE vulpes_runtime LOGIN PASSWORD :'runtime_password';
ALTER ROLE vulpes_worker LOGIN PASSWORD :'worker_password';
GRANT CONNECT ON DATABASE :"db_name" TO vulpes_runtime, vulpes_worker;
GRANT USAGE ON SCHEMA public TO vulpes_runtime, vulpes_worker;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO vulpes_runtime, vulpes_worker;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO vulpes_runtime, vulpes_worker;
SQL
