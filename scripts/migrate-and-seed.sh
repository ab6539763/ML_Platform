#!/usr/bin/env bash
# Run database migrations and seed data
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export DATABASE_URL="${DATABASE_URL:-postgresql+asyncpg://mlops:mlops@localhost:5432/mlops}"

echo "Running Alembic migrations..."
cd "$ROOT/admin-service"
alembic upgrade head

echo "Seeding default data..."
PYTHONPATH=src python3 -m admin_service.seed

echo "Migration and seed complete."
