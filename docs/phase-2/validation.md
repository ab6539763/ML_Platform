# 第二阶段验证方式

## 1. 阶段目标

交付可运行的基础框架：
- `platform-common` 公共库
- JWT + RBAC 认证授权
- `admin-service` 用户/角色/登录 API
- `gateway` 鉴权、限流、路由
- PostgreSQL + Redis + MinIO（docker-compose）
- Alembic 数据库迁移

## 2. 快速启动

### 2.1 使用 Docker Compose（推荐）

```bash
docker compose up -d --build
# 等待服务健康
docker compose ps
curl http://localhost:8000/health
```

### 2.2 本地开发启动

```bash
# 1. 初始化数据库
chmod +x scripts/*.sh
./scripts/init-db.sh

# 2. 安装依赖
pip install -e platform-common
pip install -e admin-service
pip install -e gateway
pip install pytest pytest-asyncio httpx alembic email-validator

# 3. 迁移 + 种子数据
./scripts/migrate-and-seed.sh

# 4. 启动服务（两个终端）
cd admin-service && PYTHONPATH=src uvicorn admin_service.main:app --port 8009 --reload
cd gateway && PYTHONPATH=src uvicorn gateway.main:app --port 8000 --reload
```

## 3. 验证命令

```bash
# 一键验证
./scripts/verify-phase-2.sh

# 手动验证
curl http://localhost:8000/health
curl http://localhost:8009/health

# 登录
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# 获取当前用户（替换 TOKEN）
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <TOKEN>"
```

## 4. 默认账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 超级管理员 |

## 5. 单元测试

```bash
# 创建测试库
sudo -u postgres psql -c "CREATE DATABASE mlops_test OWNER mlops;" 2>/dev/null || true

pytest platform-common/tests admin-service/tests gateway/tests -v
```

## 6. 预期响应

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "status": "healthy",
    "service": "gateway",
    "version": "0.2.0"
  },
  "trace_id": "...",
  "timestamp": "..."
}
```

## 7. 进入第三阶段条件

- [ ] verify-phase-2.sh 全部通过
- [ ] 登录/鉴权流程正常
- [ ] Alembic 迁移可重复执行
- [ ] 单元测试通过
