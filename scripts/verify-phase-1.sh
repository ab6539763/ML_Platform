#!/usr/bin/env bash
# Phase 1 verification script for MLOps Platform
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PASS=0
FAIL=0

check_dir() {
  if [ -d "$ROOT/$1" ]; then
    echo "  ✅ $1"
    PASS=$((PASS + 1))
  else
    echo "  ❌ $1"
    FAIL=$((FAIL + 1))
  fi
}

check_file() {
  if [ -f "$ROOT/$1" ]; then
    echo "  ✅ $1"
    PASS=$((PASS + 1))
  else
    echo "  ❌ $1"
    FAIL=$((FAIL + 1))
  fi
}

echo "=== Phase 1 Verification ==="
echo ""
echo "[Modules]"
for d in platform-common data-service feature-service training-service \
  algorithm-zoo tuning-service experiment-service model-registry \
  inference-service monitor-service admin-service gateway web-ui; do
  check_dir "$d"
done

echo ""
echo "[Docs]"
for f in architecture database-er tech-stack module-responsibilities validation; do
  check_file "docs/phase-1/${f}.md"
done

echo ""
echo "[Deploy Dirs]"
for d in deploy/docker deploy/k8s deploy/prometheus deploy/grafana/dashboards helm/mlops-platform/templates; do
  check_dir "$d"
done

echo ""
echo "=== Results: $PASS passed, $FAIL failed ==="
if [ "$FAIL" -gt 0 ]; then
  exit 1
fi
echo "Phase 1 verification PASSED ✅"
