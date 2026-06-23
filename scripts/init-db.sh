#!/usr/bin/env bash
# Initialize PostgreSQL database and user for MLOps Platform
set -euo pipefail

DB_NAME="${POSTGRES_DB:-mlops}"
DB_USER="${POSTGRES_USER:-mlops}"
DB_PASSWORD="${POSTGRES_PASSWORD:-mlops}"

echo "Creating database user and database..."
sudo -u postgres psql -v ON_ERROR_STOP=1 <<-SQL
DO \$\$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '${DB_USER}') THEN
    CREATE ROLE ${DB_USER} WITH LOGIN PASSWORD '${DB_PASSWORD}';
  END IF;
END
\$\$;

SELECT 'CREATE DATABASE ${DB_NAME} OWNER ${DB_USER}'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${DB_NAME}')\gexec

GRANT ALL PRIVILEGES ON DATABASE ${DB_NAME} TO ${DB_USER};
SQL

echo "Database '${DB_NAME}' ready."
