#!/usr/bin/env bash
# Run all service database migrations
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export DATABASE_URL="${DATABASE_URL:-postgresql+asyncpg://mlops:mlops@localhost:5432/mlops}"
export PATH="${HOME}/.local/bin:${PATH}"

for svc in admin-service data-service feature-service training-service tuning-service experiment-service; do
  echo "Migrating ${svc}..."
  cd "$ROOT/${svc}"
  alembic upgrade head
done

echo "Running admin seed..."
cd "$ROOT/admin-service"
PYTHONPATH=src python3 -m admin_service.seed

echo "Syncing permissions..."
PYTHONPATH=src python3 -m admin_service.sync_permissions

echo "All migrations complete."
