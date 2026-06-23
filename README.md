# MLOps Platform — 企业级机器学习与神经网络算法综合平台

[![Phase](https://img.shields.io/badge/phase-2%20foundation-green)](docs/phase-2/validation.md)
[![Python](https://img.shields.io/badge/python-3.11+-blue)](docs/phase-1/tech-stack.md)

覆盖数据管理、特征工程、模型训练、超参优化、实验跟踪、模型注册、在线推理、监控运维全生命周期的 MLOps 平台。

## 当前进度

| 阶段 | 内容 | 状态 |
|------|------|------|
| 1 | 架构设计 + 目录结构 + ER 设计 | ✅ 完成 |
| **2** | 基础框架（common、鉴权、DB、网关） | ✅ 当前 |
| 3 | 数据集管理 + 特征工程 | 待开始 |
| 4 | 算法库 + 训练引擎 | 待开始 |
| 5 | 超参优化 + 实验跟踪 | 待开始 |
| 6 | 模型注册 + 在线推理 | 待开始 |
| 7 | 模型监控 | 待开始 |
| 8 | Admin + 网关（全 REST） | 待开始 |
| 9 | 前端可视化平台 | 待开始 |
| 10 | 单元测试 + 集成测试 | 待开始 |
| 11 | Docker / K8s / CI-CD | 待开始 |

## 快速启动

### Docker Compose

```bash
docker compose up -d --build
curl http://localhost:8000/health
```

### 本地开发

```bash
# 安装依赖
pip install -e platform-common -e admin-service -e gateway
pip install pytest pytest-asyncio httpx alembic email-validator

# 初始化数据库
./scripts/init-db.sh
./scripts/migrate-and-seed.sh

# 启动服务
cd admin-service && PYTHONPATH=src uvicorn admin_service.main:app --port 8009
cd gateway && PYTHONPATH=src uvicorn gateway.main:app --port 8000
```

### 验证

```bash
./scripts/verify-phase-2.sh
```

### 默认账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 超级管理员 |

## 架构概览

```
web-ui → gateway:8000 → admin-service:8009 (+ 其他微服务)
              ↓
    platform-common + PostgreSQL + Redis + MinIO
```

## 项目结构

```
platform-common/      # 公共基础库（返回体、异常、JWT、RBAC、DB）
admin-service/        # 用户/角色/认证 API
gateway/              # API 网关（鉴权、限流、路由）
data-service/         # 数据集管理（阶段 3）
feature-service/      # 特征工程（阶段 3）
...
```

## 文档

| 文档 | 说明 |
|------|------|
| [架构设计](docs/phase-1/architecture.md) | 整体架构 |
| [数据库 ER](docs/phase-1/database-er.md) | 数据库设计 |
| [阶段 2 验证](docs/phase-2/validation.md) | 基础框架验证方式 |

## API 示例

```bash
# 健康检查
curl http://localhost:8000/health

# 登录
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# 获取当前用户
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <TOKEN>"
```

## 技术栈

- **后端**: FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, JWT, Redis
- **存储**: PostgreSQL, Redis, MinIO
- **部署**: Docker Compose（开发）

## License

MIT
