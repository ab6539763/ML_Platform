# MLOps Platform — 企业级机器学习与神经网络算法综合平台

[![Phase](https://img.shields.io/badge/phase-5%20tuning%20%26%20experiments-green)](docs/phase-5/validation.md)
[![Python](https://img.shields.io/badge/python-3.11+-blue)](docs/phase-1/tech-stack.md)

覆盖数据管理、特征工程、模型训练、超参优化、实验跟踪、模型注册、在线推理、监控运维全生命周期的 MLOps 平台。

## 当前进度

| 阶段 | 内容 | 状态 |
|------|------|------|
| 1 | 架构设计 + 目录结构 + ER 设计 | ✅ 完成 |
| 2 | 基础框架（common、鉴权、DB、网关） | ✅ 完成 |
| **3** | 数据集管理 + 特征工程 | ✅ 完成 |
| **4** | 算法库 + 训练引擎 | ✅ 完成 |
| **5** | 超参优化 + 实验跟踪 | ✅ 当前 |
| 6 | 模型注册 + 在线推理 | 待开始 |
| 7 | 模型监控 | 待开始 |
| 8 | Admin + 网关（全 REST） | 待开始 |
| 9 | 前端可视化平台 | 待开始 |
| 10 | 单元测试 + 集成测试 | 待开始 |
| 11 | Docker / K8s / CI-CD | 待开始 |

## 快速启动

```bash
docker compose up -d --build
./scripts/migrate-all.sh
./scripts/verify-phase-5.sh
```

## 服务端口

| 服务 | 端口 |
|------|------|
| gateway | 8000 |
| data-service | 8001 |
| feature-service | 8002 |
| training-service | 8003 |
| tuning-service | 8004 |
| experiment-service | 8005 |
| admin-service | 8009 |
| MinIO | 9000 |

## E2E 闭环（阶段 4）

```bash
# 登录后创建训练任务
TOKEN=$(curl -sf -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access_token'])")

# 查看算法目录
curl "http://localhost:8000/api/v1/algorithms" -H "Authorization: Bearer $TOKEN"

# 创建训练任务（需先上传数据集版本）
# 详见 docs/phase-4/validation.md
```

## E2E 闭环（阶段 3）

```bash
# 登录
TOKEN=$(curl -sf -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['access_token'])")

# 创建数据集并上传 CSV
curl -X POST http://localhost:8000/api/v1/datasets \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"my-data","format":"csv"}'

# 创建特征 Pipeline → fit → transform
# 详见 docs/phase-3/validation.md
```

## 默认账号

| 用户名 | 密码 |
|--------|------|
| admin | admin123 |

## 文档

- [架构设计](docs/phase-1/architecture.md)
- [阶段 2 验证](docs/phase-2/validation.md)
- [阶段 3 验证](docs/phase-3/validation.md)
- [阶段 4 验证](docs/phase-4/validation.md)
- [阶段 5 验证](docs/phase-5/validation.md)

## License

MIT
