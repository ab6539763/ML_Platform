#!/usr/bin/env bash
# Phase 3 end-to-end verification
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PASS=0
FAIL=0
GATEWAY_URL="${GATEWAY_URL:-http://localhost:8000}"

check() {
  if eval "$2"; then
    echo "  ✅ $1"
    PASS=$((PASS + 1))
  else
    echo "  ❌ $1"
    FAIL=$((FAIL + 1))
  fi
}

echo "=== Phase 3 Verification ==="
echo ""

echo "[Structure]"
check "data-service main" "[ -f '$ROOT/data-service/src/data_service/main.py' ]"
check "feature-service main" "[ -f '$ROOT/feature-service/src/feature_service/main.py' ]"
check "data alembic" "[ -f '$ROOT/data-service/alembic/versions/001_initial_data_schema.py' ]"
check "feature alembic" "[ -f '$ROOT/feature-service/alembic/versions/001_initial_feature_schema.py' ]"

echo ""
echo "[Unit Tests]"
export PATH="${HOME}/.local/bin:${PATH}"
if (cd "$ROOT" && python3 -m pytest data-service/tests feature-service/tests -q --tb=no 2>/dev/null); then
  echo "  ✅ phase 3 pytest"
  PASS=$((PASS + 1))
else
  echo "  ❌ phase 3 pytest"
  FAIL=$((FAIL + 1))
fi

echo ""
echo "[Service Health]"
for svc in data-service:8001 feature-service:8002; do
  name="${svc%%:*}"
  port="${svc##*:}"
  if curl -sf "http://localhost:${port}/health" | grep -q '"code":0'; then
    echo "  ✅ ${name} /health"
    PASS=$((PASS + 1))
  else
    echo "  ❌ ${name} /health"
    FAIL=$((FAIL + 1))
  fi
done

echo ""
echo "[E2E Flow via Gateway]"
LOGIN=$(curl -sf -X POST "$GATEWAY_URL/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' 2>/dev/null || echo "")
if echo "$LOGIN" | grep -q access_token; then
  echo "  ✅ login"
  PASS=$((PASS + 1))
  TOKEN=$(echo "$LOGIN" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access_token'])")

  DS_NAME="phase3-demo-$(date +%s)"
  CREATE_DS=$(curl -sf -X POST "$GATEWAY_URL/api/v1/datasets" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"name\":\"${DS_NAME}\",\"format\":\"csv\",\"description\":\"phase3 test\"}" 2>/dev/null || echo "")
  if echo "$CREATE_DS" | grep -q '"code":0'; then
    echo "  ✅ create dataset"
    PASS=$((PASS + 1))
    DS_ID=$(echo "$CREATE_DS" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

    CSV_FILE="/tmp/phase3_sample.csv"
    cat > "$CSV_FILE" <<'CSV'
name,age,income,city
Alice,30,50000,Beijing
Bob,25,60000,Shanghai
Charlie,40,70000,Guangzhou
Alice,30,50000,Beijing
CSV

    UPLOAD=$(curl -sf -X POST "$GATEWAY_URL/api/v1/datasets/${DS_ID}/versions/upload" \
      -H "Authorization: Bearer $TOKEN" \
      -F "file=@${CSV_FILE}" 2>/dev/null || echo "")
    if echo "$UPLOAD" | grep -q '"status":"ready"'; then
      echo "  ✅ upload dataset version"
      PASS=$((PASS + 1))
      VER_ID=$(echo "$UPLOAD" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

      PIPELINE=$(curl -sf -X POST "$GATEWAY_URL/api/v1/feature-pipelines" \
        -H "Authorization: Bearer $TOKEN" \
        -H "Content-Type: application/json" \
        -d "{\"name\":\"demo-pipeline\",\"dataset_version_id\":\"${VER_ID}\",\"steps\":[{\"name\":\"scale\",\"type\":\"standard_scale\",\"params\":{\"columns\":[\"age\",\"income\"]}},{\"name\":\"encode\",\"type\":\"one_hot_encode\",\"params\":{\"columns\":[\"city\"]}}]}" \
        2>/dev/null || echo "")
      if echo "$PIPELINE" | grep -q '"code":0'; then
        echo "  ✅ create feature pipeline"
        PASS=$((PASS + 1))
        PIPE_ID=$(echo "$PIPELINE" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

        FIT=$(curl -sf -X POST "$GATEWAY_URL/api/v1/feature-pipelines/${PIPE_ID}/fit" \
          -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "")
        if echo "$FIT" | grep -q '"status":"fitted"'; then
          echo "  ✅ fit pipeline"
          PASS=$((PASS + 1))

          TRANSFORM=$(curl -sf -X POST "$GATEWAY_URL/api/v1/feature-pipelines/${PIPE_ID}/transform" \
            -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "")
          if echo "$TRANSFORM" | grep -q '"code":0' && echo "$TRANSFORM" | grep -q '"row_count"'; then
            echo "  ✅ transform pipeline"
            PASS=$((PASS + 1))
          else
            echo "  ❌ transform pipeline"
            FAIL=$((FAIL + 1))
          fi
        else
          echo "  ❌ fit pipeline"
          FAIL=$((FAIL + 2))
        fi
      else
        echo "  ❌ create feature pipeline"
        FAIL=$((FAIL + 3))
      fi
    else
      echo "  ❌ upload dataset version"
      FAIL=$((FAIL + 4))
    fi
  else
    echo "  ❌ create dataset"
    FAIL=$((FAIL + 5))
  fi
else
  echo "  ❌ login"
  FAIL=$((FAIL + 6))
fi

echo ""
echo "=== Results: $PASS passed, $FAIL failed ==="
if [ "$FAIL" -gt 0 ]; then
  exit 1
fi
echo "Phase 3 verification PASSED ✅"
