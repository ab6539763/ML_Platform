# 第五阶段验证说明

## 范围

- `tuning-service`（8004）：Optuna 超参搜索、试验管理、最优参数与可视化数据
- `experiment-service`（8005）：实验/运行/指标跟踪、MLflow 轻量同步、多运行对比

## 本地验证

```bash
uv sync
./scripts/migrate-all.sh

# 启动 tuning-service、tuning-worker、experiment-service、gateway 等
./scripts/verify-phase-5.sh
```

## 核心 API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/experiments` | 创建实验 |
| POST | `/api/v1/experiments/{id}/runs` | 创建运行 |
| POST | `/api/v1/experiments/compare` | 多运行对比 |
| POST | `/api/v1/tuning/studies` | 创建调优研究 |
| GET | `/api/v1/tuning/studies/{id}/best-params` | 最优超参数 |

## 权限

- `tuning:read` / `tuning:write` / `tuning:manage`
- `experiment:read` / `experiment:write`

## Celery Broker

- training：`redis://.../1`（backend `/2`）
- tuning：`redis://.../3`（backend `/4`）
