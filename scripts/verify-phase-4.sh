#!/usr/bin/env bash
# 第四阶段端到端验证：算法库 + 训练服务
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

echo "=== 第四阶段验证 ==="
echo ""

echo "[目录结构]"
check "algorithm-zoo 注册表" "[ -f '$ROOT/algorithm-zoo/src/algorithm_zoo/registry.py' ]"
check "training-service main" "[ -f '$ROOT/training-service/src/training_service/main.py' ]"
check "training alembic" "[ -f '$ROOT/training-service/alembic/versions/001_initial_training_schema.py' ]"

echo ""
echo "[单元测试]"
export PATH="${HOME}/.local/bin:${PATH}"
if (cd "$ROOT" && python3 -m pytest algorithm-zoo/tests training-service/tests -q --tb=no 2>/dev/null); then
  echo "  ✅ 第四阶段 pytest"
  PASS=$((PASS + 1))
else
  echo "  ❌ 第四阶段 pytest"
  FAIL=$((FAIL + 1))
fi

echo ""
echo "[服务健康检查]"
for svc in training-service:8003; do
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
echo "[E2E 训练流程（经 Gateway）]"
LOGIN=$(curl -sf -X POST "$GATEWAY_URL/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' 2>/dev/null || echo "")
if echo "$LOGIN" | grep -q access_token; then
  echo "  ✅ 登录"
  PASS=$((PASS + 1))
  TOKEN=$(echo "$LOGIN" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access_token'])")

  ALGOS=$(curl -sf "$GATEWAY_URL/api/v1/algorithms?page=1&page_size=20" \
    -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "")
  if echo "$ALGOS" | grep -q 'random_forest_classifier'; then
    echo "  ✅ 算法列表"
    PASS=$((PASS + 1))
  else
    echo "  ❌ 算法列表"
    FAIL=$((FAIL + 1))
  fi

  DS_NAME="phase4-demo-$(date +%s)"
  CREATE_DS=$(curl -sf -X POST "$GATEWAY_URL/api/v1/datasets" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"name\":\"${DS_NAME}\",\"format\":\"csv\",\"description\":\"phase4 test\"}" 2>/dev/null || echo "")
  if echo "$CREATE_DS" | grep -q '"code":0'; then
    echo "  ✅ 创建数据集"
    PASS=$((PASS + 1))
    DS_ID=$(echo "$CREATE_DS" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

    CSV_FILE="/tmp/phase4_sample.csv"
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
      echo "  ✅ 上传数据集版本"
      PASS=$((PASS + 1))
      VER_ID=$(echo "$UPLOAD" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

      JOB=$(curl -sf -X POST "$GATEWAY_URL/api/v1/training/jobs" \
        -H "Authorization: Bearer $TOKEN" \
        -H "Content-Type: application/json" \
        -d "{\"name\":\"phase4-rf\",\"algorithm_name\":\"random_forest_classifier\",\"dataset_version_id\":\"${VER_ID}\",\"target_column\":\"label\",\"hyperparameters\":{\"n_estimators\":10}}" \
        2>/dev/null || echo "")
      if echo "$JOB" | grep -q '"status":"pending"'; then
        echo "  ✅ 创建训练任务"
        PASS=$((PASS + 1))
        JOB_ID=$(echo "$JOB" | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

        COMPLETED=0
        for _ in $(seq 1 30); do
          STATUS=$(curl -sf "$GATEWAY_URL/api/v1/training/jobs/${JOB_ID}" \
            -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "")
          if echo "$STATUS" | grep -q '"status":"completed"'; then
            COMPLETED=1
            break
          fi
          if echo "$STATUS" | grep -q '"status":"failed"'; then
            break
          fi
          sleep 2
        done
        if [ "$COMPLETED" -eq 1 ]; then
          echo "  ✅ 训练任务完成"
          PASS=$((PASS + 1))

          METRICS=$(curl -sf "$GATEWAY_URL/api/v1/training/jobs/${JOB_ID}/metrics" \
            -H "Authorization: Bearer $TOKEN" 2>/dev/null || echo "")
          if echo "$METRICS" | grep -q 'val_accuracy'; then
            echo "  ✅ 训练指标记录"
            PASS=$((PASS + 1))
          else
            echo "  ❌ 训练指标记录"
            FAIL=$((FAIL + 1))
          fi
        else
          echo "  ❌ 训练任务完成（超时或失败）"
          FAIL=$((FAIL + 1))
        fi
      else
        echo "  ❌ 创建训练任务"
        FAIL=$((FAIL + 1))
      fi
    else
      echo "  ❌ 上传数据集版本"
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
echo "第四阶段验证通过 ✅"
