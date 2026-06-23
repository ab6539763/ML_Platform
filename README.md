# MLOps Platform — 企业级机器学习与神经网络算法综合平台

[![Phase](https://img.shields.io/badge/phase-1%20architecture-blue)](docs/phase-1/architecture.md)
[![Python](https://img.shields.io/badge/python-3.11-blue)](docs/phase-1/tech-stack.md)
[![Vue](https://img.shields.io/badge/vue-3.x-green)](docs/phase-1/tech-stack.md)

覆盖数据管理、特征工程、模型训练、超参优化、实验跟踪、模型注册、在线推理、监控运维全生命周期的 MLOps 平台。

## 当前进度

| 阶段 | 内容 | 状态 |
|------|------|------|
| **1** | 架构设计 + 目录结构 + ER 设计 | ✅ 当前 |
| 2 | 基础框架（common、鉴权、DB） | 待开始 |
| 3 | 数据集管理 + 特征工程 | 待开始 |
| 4 | 算法库 + 训练引擎 | 待开始 |
| 5 | 超参优化 + 实验跟踪 | 待开始 |
| 6 | 模型注册 + 在线推理 | 待开始 |
| 7 | 模型监控 | 待开始 |
| 8 | Admin + 网关 | 待开始 |
| 9 | 前端可视化平台 | 待开始 |
| 10 | 单元测试 + 集成测试 | 待开始 |
| 11 | Docker / K8s / CI-CD | 待开始 |

## 架构概览

```
web-ui → gateway → [data|feature|training|tuning|experiment|registry|inference|monitor|admin]-service
                         ↓
              platform-common + algorithm-zoo + Celery Workers
                         ↓
              PostgreSQL + Redis + MinIO + MLflow + Prometheus + Grafana
```

## 项目结构

```
platform-common/      # 公共基础库
data-service/         # 数据集管理
feature-service/      # 特征工程
training-service/     # 训练引擎
algorithm-zoo/        # 算法库
tuning-service/       # 超参优化
experiment-service/   # 实验跟踪
model-registry/       # 模型注册中心
inference-service/    # 在线推理
monitor-service/      # 模型监控
admin-service/        # 系统管理
gateway/              # API 网关
web-ui/               # 前端管理平台
```

## 设计文档（第一阶段）

| 文档 | 说明 |
|------|------|
| [架构设计](docs/phase-1/architecture.md) | 逻辑/部署/安全/数据流架构 |
| [数据库 ER 设计](docs/phase-1/database-er.md) | 9 Schema、25+ 表、完整 DDL |
| [技术选型](docs/phase-1/tech-stack.md) | 技术栈理由与风险评估 |
| [模块职责](docs/phase-1/module-responsibilities.md) | 13 模块职责与 API |
| [验证方式](docs/phase-1/validation.md) | 第一阶段验证清单 |

## 第一阶段验证

```bash
chmod +x scripts/verify-phase-1.sh
./scripts/verify-phase-1.sh
```

## 技术栈

- **算法**: PyTorch 2.x, Lightning, sklearn, XGBoost, LightGBM, Optuna, MLflow
- **后端**: FastAPI, Celery, SQLAlchemy 2.0, Pydantic v2
- **存储**: PostgreSQL, Redis, MinIO
- **前端**: Vue3, TypeScript, Element Plus, ECharts
- **部署**: Docker, Kubernetes, Helm, GitHub Actions
- **监控**: Prometheus, Grafana

## License

MIT
