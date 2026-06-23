# 第三阶段验证方式

## 阶段目标

- data-service：数据集上传、版本管理、统计分析、质量检测、预览
- feature-service：特征 Pipeline 创建、拟合、变换
- 网关路由更新，Docker Compose 集成 MinIO

## 快速启动

```bash
# 安装依赖
pip install -e platform-common -e admin-service -e data-service -e feature-service -e gateway
pip install pytest pytest-asyncio httpx alembic email-validator pyarrow

# 数据库迁移（含 admin/data/feature 三个 schema）
./scripts/migrate-all.sh

# 启动 MinIO（若未使用 docker-compose）
mkdir -p /tmp/minio-data
minio server /tmp/minio-data --address :9000 &

# 启动服务
cd admin-service && PYTHONPATH=src uvicorn admin_service.main:app --port 8009 &
cd data-service && PYTHONPATH=src uvicorn data_service.main:app --port 8001 &
cd feature-service && PYTHONPATH=src uvicorn feature_service.main:app --port 8002 &
cd gateway && PYTHONPATH=src uvicorn gateway.main:app --port 8000 &
```

## 验证

```bash
chmod +x scripts/verify-phase-3.sh
./scripts/verify-phase-3.sh
```

## E2E 闭环

1. 登录获取 Token
2. 创建数据集 → 上传 CSV
3. 查看统计与质量报告
4. 创建特征 Pipeline → fit → transform

## 单元测试

```bash
pytest data-service/tests feature-service/tests -v
```
