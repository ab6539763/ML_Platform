# 第四阶段验证说明

## 范围

- `algorithm-zoo`：可插拔算法库（sklearn / XGBoost / LightGBM / PyTorch MLP）
- `training-service`：训练任务 API、Celery 异步训练、SSE 实时指标、检查点续训

## 本地验证

```bash
# 安装依赖
uv sync

# 数据库迁移
./scripts/migrate-all.sh

# 启动服务（需 PostgreSQL、Redis、MinIO）
# admin:8009, data:8001, feature:8002, training:8003, gateway:8000
# Celery Worker: celery -A training_service.workers.celery_app worker --loglevel=info

./scripts/verify-phase-4.sh
```

## 默认端口

| 服务 | 端口 |
|------|------|
| gateway | 8000 |
| data-service | 8001 |
| feature-service | 8002 |
| training-service | 8003 |
| admin-service | 8009 |

## API 示例

- `GET /api/v1/algorithms` — 算法目录
- `POST /api/v1/training/jobs` — 创建训练任务
- `GET /api/v1/training/jobs/{id}/metrics/stream` — SSE 实时指标
