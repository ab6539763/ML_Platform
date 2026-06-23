#!/usr/bin/env bash
# Phase 2 verification script
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PASS=0
FAIL=0
GATEWAY_URL="${GATEWAY_URL:-http://localhost:8000}"
ADMIN_URL="${ADMIN_URL:-http://localhost:8009}"

check() {
  if eval "$2"; then
    echo "  ✅ $1"
    PASS=$((PASS + 1))
  else
    echo "  ❌ $1"
    FAIL=$((FAIL + 1))
  fi
}

echo "=== Phase 2 Verification ==="
echo ""

echo "[Structure]"
check "platform-common exists" "[ -d '$ROOT/platform-common/src/platform_common' ]"
check "admin-service main.py" "[ -f '$ROOT/admin-service/src/admin_service/main.py' ]"
check "gateway main.py" "[ -f '$ROOT/gateway/src/gateway/main.py' ]"
check "docker-compose.yml" "[ -f '$ROOT/docker-compose.yml' ]"
check "alembic migration" "[ -f '$ROOT/admin-service/alembic/versions/001_initial_admin_schema.py' ]"

echo ""
echo "[Unit Tests]"
cd "$ROOT"
if python3 -m pytest platform-common/tests admin-service/tests gateway/tests -q --tb=no 2>/dev/null; then
  echo "  ✅ pytest passed"
  PASS=$((PASS + 1))
else
  echo "  ❌ pytest failed"
  FAIL=$((FAIL + 1))
fi

echo ""
echo "[API Health Checks]"
if curl -sf "$GATEWAY_URL/health" | grep -q '"code":0'; then
  echo "  ✅ gateway /health"
  PASS=$((PASS + 1))
else
  echo "  ❌ gateway /health (is service running at $GATEWAY_URL?)"
  FAIL=$((FAIL + 1))
fi

if curl -sf "$ADMIN_URL/health" | grep -q '"code":0'; then
  echo "  ✅ admin-service /health"
  PASS=$((PASS + 1))
else
  echo "  ❌ admin-service /health (is service running at $ADMIN_URL?)"
  FAIL=$((FAIL + 1))
fi

echo ""
echo "[Auth Flow]"
LOGIN_RESP=$(curl -sf -X POST "$GATEWAY_URL/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' 2>/dev/null || echo "")

if echo "$LOGIN_RESP" | grep -q 'access_token'; then
  echo "  ✅ login via gateway"
  PASS=$((PASS + 1))
  TOKEN=$(echo "$LOGIN_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access_token'])")
  ME_RESP=$(curl -sf "$GATEWAY_URL/api/v1/auth/me" -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "")
  if echo "$ME_RESP" | grep -q '"username":"admin"'; then
    echo "  ✅ /auth/me with token"
    PASS=$((PASS + 1))
  else
    echo "  ❌ /auth/me with token"
    FAIL=$((FAIL + 1))
  fi
else
  echo "  ❌ login via gateway"
  FAIL=$((FAIL + 2))
fi

echo ""
echo "=== Results: $PASS passed, $FAIL failed ==="
if [ "$FAIL" -gt 0 ]; then
  exit 1
fi
echo "Phase 2 verification PASSED ✅"
