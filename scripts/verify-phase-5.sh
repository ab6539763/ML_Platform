#!/usr/bin/env bash
# 第五阶段端到端验证：超参优化 + 实验跟踪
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

echo "=== 第五阶段验证 ==="
echo ""

echo "[目录结构]"
check "tuning-service main" "[ -f '$ROOT/tuning-service/src/tuning_service/main.py' ]"
check "experiment-service main" "[ -f '$ROOT/experiment-service/src/experiment_service/main.py' ]"
check "tuning alembic" "[ -f '$ROOT/tuning-service/alembic/versions/001_initial_tuning_schema.py' ]"
check "experiment alembic" "[ -f '$ROOT/experiment-service/alembic/versions/001_initial_experiment_schema.py' ]"

echo ""
echo "[单元测试]"
export PATH="${HOME}/.local/bin:${PATH}"
if (cd "$ROOT" && python3 -m pytest tuning-service/tests experiment-service/tests -q --tb=no 2>/dev/null); then
  echo "  ✅ 第五阶段 pytest"
  PASS=$((PASS + 1))
else
  echo "  ❌ 第五阶段 pytest"
  FAIL=$((FAIL + 1))
fi

echo ""
echo "[服务健康检查]"
for svc in tuning-service:8004 experiment-service:8005; do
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
echo "[E2E 调优与实验流程]"
LOGIN=$(curl -sf -X POST "$GATEWAY_URL/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' 2>/dev/null || echo "")
if echo "$LOGIN" | grep -q access_token; then
  echo "  ✅ 登录"
  PASS=$((PASS + 1))
  TOKEN=$(echo "$LOGIN" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access_token'])")

  EXP=$(curl -sf -X POST "$GATEWAY_URL/api/v1/experiments" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"name":"phase5-exp-'"$(date +%s)"'","description":"第五阶段测试实验","tags":{"phase":"5"}}' \
    2>/dev/null || echo "")
  if echo "$EXP" | grep -q '"code":0'; then
    echo "  ✅ 创建实验"
    PASS=$((PASS + 1))
    EXP_ID=$(echo "$EXP" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
  else
    echo "  ❌ 创建实验"
    FAIL=$((FAIL + 1))
    EXP_ID=""
  fi

  DS_NAME="phase5-demo-$(date +%s)"
  CREATE_DS=$(curl -sf -X POST "$GATEWAY_URL/api/v1/datasets" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"name\":\"${DS_NAME}\",\"format\":\"csv\"}" 2>/dev/null || echo "")
  if echo "$CREATE_DS" | grep -q '"code":0'; then
    echo "  ✅ 创建数据集"
    PASS=$((PASS + 1))
    DS_ID=$(echo "$CREATE_DS" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

    CSV_FILE="/tmp/phase5_sample.csv"
    cat > "$CSV_FILE" <<'CSV'
f1,f2,label
1.0,0.1,0
2.0,0.2,0
3.0,0.3,0
4.0,0.4,1
5.0,0.5,1
6.0,0.6,1
7.0,0.7,1
8.0,0.8,0
CSV

    UPLOAD=$(curl -sf -X POST "$GATEWAY_URL/api/v1/datasets/${DS_ID}/versions/upload" \
      -H "Authorization: Bearer $TOKEN" \
      -F "file=@${CSV_FILE}" 2>/dev/null || echo "")
    if echo "$UPLOAD" | grep -q '"status":"ready"'; then
      echo "  ✅ 上传数据集"
      PASS=$((PASS + 1))
      VER_ID=$(echo "$UPLOAD" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

      STUDY_JSON=$(python3 <<PY
import json
body = {
    "name": "phase5-tuning",
    "algorithm_name": "random_forest_classifier",
    "dataset_version_id": "${VER_ID}",
    "target_column": "label",
    "n_trials": 3,
    "search_space": {
        "n_estimators": {"type": "int", "low": 10, "high": 20, "step": 5}
    },
}
exp_id = "${EXP_ID}"
if exp_id:
    body["experiment_id"] = exp_id
print(json.dumps(body))
PY
)

      STUDY=$(curl -sf -X POST "$GATEWAY_URL/api/v1/tuning/studies" \
        -H "Authorization: Bearer $TOKEN" \
        -H "Content-Type: application/json" \
        -d "$STUDY_JSON" 2>/dev/null || echo "")
      if echo "$STUDY" | grep -q '"status":"pending"'; then
        echo "  ✅ 创建调优研究"
        PASS=$((PASS + 1))
        STUDY_ID=$(echo "$STUDY" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

        COMPLETED=0
        for _ in $(seq 1 40); do
          STATUS=$(curl -sf "$GATEWAY_URL/api/v1/tuning/studies/${STUDY_ID}" \
            -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "")
          if echo "$STATUS" | grep -q '"status":"completed"'; then
            COMPLETED=1
            break
          fi
          if echo "$STATUS" | grep -q '"status":"failed"'; then
            echo "$STATUS" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('data',{}).get('error_message',''))" 2>/dev/null || true
            break
          fi
          sleep 2
        done

        if [ "$COMPLETED" -eq 1 ]; then
          echo "  ✅ 调优研究完成"
          PASS=$((PASS + 1))

          BEST=$(curl -sf "$GATEWAY_URL/api/v1/tuning/studies/${STUDY_ID}/best-params" \
            -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "")
          if echo "$BEST" | grep -q '"params"'; then
            echo "  ✅ 获取最优超参数"
            PASS=$((PASS + 1))
          else
            echo "  ❌ 获取最优超参数"
            FAIL=$((FAIL + 1))
          fi

          if [ -n "$EXP_ID" ]; then
            RUNS=$(curl -sf "$GATEWAY_URL/api/v1/experiments/${EXP_ID}/runs" \
              -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "")
            if echo "$RUNS" | grep -q '"status":"finished"'; then
              echo "  ✅ 实验运行已记录"
              PASS=$((PASS + 1))
            else
              echo "  ❌ 实验运行已记录"
              FAIL=$((FAIL + 1))
            fi
          fi
        else
          echo "  ❌ 调优研究完成（超时或失败）"
          FAIL=$((FAIL + 1))
        fi
      else
        echo "  ❌ 创建调优研究"
        FAIL=$((FAIL + 1))
      fi
    else
      echo "  ❌ 上传数据集"
      FAIL=$((FAIL + 1))
    fi
  else
    echo "  ❌ 创建数据集"
    FAIL=$((FAIL + 1))
  fi
else
  echo "  ❌ 登录"
  FAIL=$((FAIL + 1))
fi

echo ""
echo "=== 结果: $PASS 通过, $FAIL 失败 ==="
if [ "$FAIL" -gt 0 ]; then
  exit 1
fi
echo "第五阶段验证通过 ✅"
