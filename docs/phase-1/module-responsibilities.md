# MLOps Platform — 模块职责说明（第一阶段）

## 1. Monorepo 目录结构

```
mlops-platform/
├── README.md                          # 项目总览与快速开始
├── pyproject.toml                     # 根级依赖管理（workspace）
├── docker-compose.yml                 # 开发环境一键启动
├── .github/
│   └── workflows/
│       ├── ci.yml                     # CI: lint → test → build
│       └── cd.yml                     # CD: push image → deploy
├── docs/
│   └── phase-1/                       # 第一阶段设计文档
├── scripts/
│   ├── init-db.sh                     # 数据库初始化
│   ├── seed-data.sh                   # 种子数据
│   └── smoke-test.sh                  # 冒烟测试
├── deploy/
│   ├── docker/
│   │   ├── Dockerfile.cpu             # CPU 多阶段镜像
│   │   └── Dockerfile.gpu             # GPU 多阶段镜像
│   ├── k8s/                           # K8s 原始清单（备用）
│   ├── prometheus/
│   │   └── prometheus.yml
│   └── grafana/
│       └── dashboards/
├── helm/
│   └── mlops-platform/                # Helm Chart
│       ├── Chart.yaml
│       ├── values.yaml
│       ├── values-dev.yaml
│       ├── values-prod.yaml
│       └── templates/
│
├── platform-common/                   # [1] 公共基础库
│   ├── pyproject.toml
│   ├── src/platform_common/
│   │   ├── api/                       # 统一返回体、分页
│   │   ├── auth/                      # JWT 工具、密码哈希
│   │   ├── config/                    # 配置加载（环境变量）
│   │   ├── db/                        # SQLAlchemy Base、Session
│   │   ├── exceptions/                # 业务异常体系
│   │   ├── logging/                   # structlog 配置
│   │   ├── middleware/                # traceId、异常处理中间件
│   │   ├── schemas/                   # 公共 Pydantic 模型
│   │   └── utils/                     # 工具函数
│   └── tests/
│
├── data-service/                      # [2] 数据集管理
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic/                       # 数据库迁移
│   ├── src/data_service/
│   │   ├── api/                       # FastAPI 路由
│   │   │   ├── v1/
│   │   │   │   ├── datasets.py
│   │   │   │   ├── versions.py
│   │   │   │   └── quality.py
│   │   │   └── deps.py
│   │   ├── core/                      # 业务配置
│   │   ├── models/                    # SQLAlchemy ORM
│   │   ├── repositories/             # 数据访问层
│   │   ├── services/                  # 业务逻辑
│   │   │   ├── upload.py              # 分片上传
│   │   │   ├── statistics.py          # 统计分析
│   │   │   └── quality.py             # 质量检测
│   │   └── schemas/                   # Pydantic 请求/响应
│   └── tests/
│       ├── unit/
│       └── integration/
│
├── feature-service/                   # [3] 特征工程
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic/
│   ├── src/feature_service/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── services/
│   │   │   ├── transform.py           # 特征变换
│   │   │   ├── selection.py           # 特征选择
│   │   │   └── pipeline.py            # Pipeline 编排
│   │   ├── pipelines/                 # 预置 Pipeline 模板
│   │   └── schemas/
│   └── tests/
│
├── training-service/                  # [4] 训练引擎
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic/
│   ├── src/training_service/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── services/
│   │   │   ├── job_manager.py         # 任务生命周期
│   │   │   ├── checkpoint.py          # 断点续训
│   │   │   └── metrics_publisher.py   # 实时指标推送
│   │   ├── workers/                   # Celery 任务
│   │   │   ├── celery_app.py
│   │   │   └── training_tasks.py
│   │   ├── engines/                   # 训练引擎抽象
│   │   │   ├── base.py
│   │   │   ├── sklearn_engine.py
│   │   │   └── pytorch_engine.py
│   │   └── schemas/
│   └── tests/
│
├── algorithm-zoo/                     # [5] 算法库
│   ├── pyproject.toml
│   ├── src/algorithm_zoo/
│   │   ├── registry.py                # 算法注册中心
│   │   ├── classic/                     # 经典 ML
│   │   │   ├── linear.py
│   │   │   ├── tree.py
│   │   │   └── ensemble.py
│   │   ├── neural/                      # 深度学习
│   │   │   ├── cnn.py
│   │   │   ├── rnn.py
│   │   │   ├── transformer.py
│   │   │   └── autoencoder.py
│   │   └── utils/
│   └── tests/
│
├── tuning-service/                    # [6] 超参优化
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic/
│   ├── src/tuning_service/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── services/
│   │   │   └── optuna_runner.py        # Optuna 集成
│   │   ├── workers/
│   │   │   └── tuning_tasks.py
│   │   └── schemas/
│   └── tests/
│
├── experiment-service/                # [7] 实验跟踪
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic/
│   ├── src/experiment_service/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── services/
│   │   │   ├── experiment.py
│   │   │   └── comparison.py          # 多实验对比
│   │   ├── mlflow_client/             # MLflow 封装
│   │   └── schemas/
│   └── tests/
│
├── model-registry/                    # [8] 模型注册中心
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic/
│   ├── src/model_registry/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── services/
│   │   │   ├── registry.py
│   │   │   └── stage.py               # 阶段流转
│   │   └── schemas/
│   └── tests/
│
├── inference-service/                 # [9] 在线推理
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic/
│   ├── src/inference_service/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── runtime/                   # 模型运行时
│   │   │   ├── pytorch_runtime.py
│   │   │   └── onnx_runtime.py
│   │   ├── ab_test/                   # A/B 测试
│   │   │   └── traffic_splitter.py
│   │   └── schemas/
│   └── tests/
│
├── monitor-service/                   # [10] 模型监控
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic/
│   ├── src/monitor_service/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── drift/                     # 漂移检测
│   │   │   ├── psi.py
│   │   │   └── ks_test.py
│   │   ├── alerts/                    # 告警
│   │   │   └── alert_manager.py
│   │   └── schemas/
│   └── tests/
│
├── admin-service/                     # [11] 管理后台
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic/
│   ├── src/admin_service/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── audit/                     # 审计
│   │   └── schemas/
│   └── tests/
│
├── gateway/                           # [12] API 网关
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── src/gateway/
│   │   ├── api/
│   │   ├── middleware/
│   │   │   ├── auth.py                # JWT 校验
│   │   │   ├── rate_limit.py          # 限流
│   │   │   └── audit.py              # 审计注入
│   │   ├── routing/
│   │   │   └── proxy.py              # 反向代理路由
│   │   └── rate_limit/
│   └── tests/
│
└── web-ui/                            # [13] 前端
    ├── package.json
    ├── vite.config.ts
    ├── tsconfig.json
    ├── Dockerfile
    ├── public/
    ├── src/
    │   ├── api/                       # API 客户端
    │   ├── assets/
    │   ├── components/                # 公共组件
    │   ├── composables/               # 组合式函数
    │   ├── layouts/                   # 布局
    │   ├── router/                    # 路由
    │   ├── stores/                    # Pinia Store
    │   ├── types/                     # TS 类型
    │   ├── utils/
    │   └── views/                     # 页面
    │       ├── dashboard/             # 总览仪表盘
    │       ├── dataset/               # 数据集管理
    │       ├── training/              # 训练中心
    │       ├── algorithm/             # 算法库
    │       ├── tuning/                # 超参优化
    │       ├── experiment/            # 实验对比
    │       ├── model/                 # 模型仓库
    │       ├── deployment/            # 部署管理
    │       ├── monitor/               # 模型监控
    │       └── admin/                 # 系统管理
    └── tests/
```

---

## 2. 各模块职责详述

### 2.1 platform-common（公共基础库）

| 职责 | 说明 |
|------|------|
| 统一返回体 | `ApiResponse[T]` 泛型响应包装 |
| 异常体系 | `BaseError` → `NotFoundError` / `ValidationError` / `AuthError` 等 |
| 配置管理 | 基于 `pydantic-settings` 的环境变量加载 |
| 数据库 | SQLAlchemy `Base`, `async_sessionmaker`, 通用 Mixin |
| 认证工具 | JWT 编解码、密码 bcrypt 哈希 |
| 日志 | structlog JSON 格式化 + traceId 注入 |
| 中间件 | 全局异常捕获、请求日志、traceId 生成 |
| 常量 | 错误码枚举、状态枚举 |

**对外接口**：Python 包 `platform_common`，被所有后端服务依赖。

---

### 2.2 data-service（数据集管理）

| 职责 | 说明 |
|------|------|
| 数据集 CRUD | 创建、查询、更新、删除（软删除）数据集 |
| 多格式上传 | CSV、Parquet、JSON、图像文件夹 |
| 版本管理 | 语义化版本号、父子版本血缘 |
| 分片上传 | MinIO multipart upload，支持断点续传 |
| 统计分析 | 缺失值、分布、相关性自动计算 |
| 质量检测 | 重复值、异常值、类型不一致检测 |
| 数据预览 | 分页预览前 N 行 / 图像缩略图 |

**核心 API**：
- `POST /api/v1/datasets` — 创建数据集
- `POST /api/v1/datasets/{id}/versions/upload` — 上传新版本
- `GET /api/v1/datasets/{id}/versions/{vid}/statistics` — 获取统计
- `GET /api/v1/datasets/{id}/versions/{vid}/quality-report` — 质量报告
- `GET /api/v1/datasets/{id}/versions/{vid}/preview` — 数据预览

---

### 2.3 feature-service（特征工程）

| 职责 | 说明 |
|------|------|
| 特征集管理 | 定义特征实体与特征列 |
| 特征变换 | 标准化、编码、多项式、分箱等 |
| 特征选择 | 方差阈值、相关性、RFE、重要性排序 |
| Pipeline 编排 | 多步骤特征工程流水线 |
| Pipeline 持久化 | sklearn Pipeline / 自定义序列化存储至 MinIO |
| 特征版本 | Pipeline 版本管理与回滚 |

**核心 API**：
- `POST /api/v1/feature-sets` — 创建特征集
- `POST /api/v1/feature-pipelines` — 创建 Pipeline
- `POST /api/v1/feature-pipelines/{id}/fit` — 拟合 Pipeline
- `POST /api/v1/feature-pipelines/{id}/transform` — 变换数据

---

### 2.4 training-service（训练引擎）

| 职责 | 说明 |
|------|------|
| 训练任务管理 | 创建、查询、取消、暂停、恢复 |
| 异步执行 | Celery Worker 消费训练任务 |
| 统一训练接口 | `BaseTrainer` 抽象，适配 sklearn / PyTorch |
| 实时指标 | Redis Pub/Sub → SSE/WebSocket 推送 |
| Checkpoint | 断点保存与恢复训练 |
| GPU 调度 | 队列优先级 + 资源配额检查 |
| 训练日志 | 结构化日志流式回传 |

**核心 API**：
- `POST /api/v1/training/jobs` — 创建训练任务
- `GET /api/v1/training/jobs/{id}` — 查询任务状态
- `POST /api/v1/training/jobs/{id}/cancel` — 取消任务
- `POST /api/v1/training/jobs/{id}/resume` — 恢复训练
- `GET /api/v1/training/jobs/{id}/metrics/stream` — SSE 指标流
- `GET /api/v1/training/jobs/{id}/logs/stream` — SSE 日志流

---

### 2.5 algorithm-zoo（算法库）

| 职责 | 说明 |
|------|------|
| 算法注册 | 装饰器 `@register_algorithm` 自动注册 |
| 经典 ML | 线性回归/逻辑回归、决策树、随机森林、XGBoost、LightGBM、SVM |
| 深度学习 | CNN（ResNet）、RNN/LSTM、Transformer、AutoEncoder |
| 参数 Schema | 每个算法声明 Pydantic 参数模型，供前端表单渲染 |
| 统一接口 | `fit()`, `predict()`, `evaluate()`, `save()`, `load()` |

**插件机制**：
```python
@register_algorithm(name="xgboost_classifier", category="classic", framework="xgboost")
class XGBoostClassifier(BaseAlgorithm):
  class Params(BaseModel):
    n_estimators: int = 100
    max_depth: int = 6
    learning_rate: float = 0.1
```

---

### 2.6 tuning-service（超参优化）

| 职责 | 说明 |
|------|------|
| 搜索空间配置 | 声明式 JSON 定义超参范围 |
| 采样策略 | Grid / Random / TPE（贝叶斯） |
| 并行试验 | Optuna n_jobs + Celery 并行 |
| 早停剪枝 | Median Pruner / Hyperband |
| 结果回填 | 最优参数自动更新到训练配置 |
| 可视化数据 | 提供平行坐标图、重要性、收敛曲线数据 |

**核心 API**：
- `POST /api/v1/tuning/studies` — 创建调优研究
- `GET /api/v1/tuning/studies/{id}` — 查询进度
- `GET /api/v1/tuning/studies/{id}/trials` — 试验列表
- `GET /api/v1/tuning/studies/{id}/best-params` — 最优参数

---

### 2.7 experiment-service（实验跟踪）

| 职责 | 说明 |
|------|------|
| MLflow 集成 | 实验/Run/Metric/Artifact 同步 |
| 实验管理 | 创建、标签、搜索 |
| 多实验对比 | 指标横向对比、曲线叠加 |
| 可视化数据 | 混淆矩阵、ROC、PR 曲线数据接口 |

**核心 API**：
- `POST /api/v1/experiments` — 创建实验
- `GET /api/v1/experiments/{id}/runs` — 运行列表
- `POST /api/v1/experiments/compare` — 多实验对比
- `GET /api/v1/experiments/runs/{id}/artifacts` — 获取 Artifact

---

### 2.8 model-registry（模型注册中心）

| 职责 | 说明 |
|------|------|
| 模型注册 | 名称 + 版本 + 元数据 |
| 版本管理 | 语义化版本、指标快照 |
| 阶段流转 | None → Staging → Production → Archived |
| 一键回滚 | Production 回退到指定版本 |
| MLflow 同步 | 双向同步 Model Registry |

**核心 API**：
- `POST /api/v1/models` — 注册模型
- `POST /api/v1/models/{name}/versions` — 新版本
- `PUT /api/v1/models/{name}/versions/{ver}/stage` — 阶段流转
- `GET /api/v1/models/{name}/versions` — 版本列表

---

### 2.9 inference-service（在线推理）

| 职责 | 说明 |
|------|------|
| 模型部署 | 加载注册模型，创建推理端点 |
| 实时推理 | 单条 / 小批量预测 |
| 批量推理 | 异步大批量预测任务 |
| ONNX 加速 | 自动 ONNX 转换与推理 |
| A/B 测试 | 流量分配、效果对比 |
| 灰度发布 | 多版本权重路由 |
| 推理监控 | 延迟、QPS、错误率上报 |

**核心 API**：
- `POST /api/v1/deployments` — 创建部署
- `POST /api/v1/deployments/{id}/predict` — 实时预测
- `POST /api/v1/deployments/{id}/batch-predict` — 批量预测
- `PUT /api/v1/deployments/{id}/traffic` — 灰度配置
- `POST /api/v1/deployments/{id}/ab-test` — 创建 A/B 实验

---

### 2.10 monitor-service（模型监控）

| 职责 | 说明 |
|------|------|
| 数据漂移 | PSI、KS 检验 |
| 概念漂移 | 预测分布变化检测 |
| 性能监控 | 准确率衰减追踪 |
| 推理监控 | 延迟 P99、QPS、错误率 |
| 告警管理 | 规则配置、告警触发/解决/静默 |

**核心 API**：
- `POST /api/v1/monitor/drift/check` — 触发漂移检测
- `GET /api/v1/monitor/deployments/{id}/metrics` — 监控指标
- `GET /api/v1/monitor/alerts` — 告警列表
- `PUT /api/v1/monitor/alerts/{id}/resolve` — 解决告警

---

### 2.11 admin-service（管理后台）

| 职责 | 说明 |
|------|------|
| 用户管理 | CRUD、启用/禁用 |
| 角色管理 | CRUD、权限分配 |
| 权限管理 | 权限码注册与查询 |
| 资源配额 | GPU 时长、存储空间、并发任务数 |
| 系统监控 | 各服务健康状态、资源使用 |
| 审计日志 | 查询、导出 |

**核心 API**：
- `POST /api/v1/admin/users` — 创建用户
- `POST /api/v1/auth/login` — 登录获取 JWT
- `POST /api/v1/auth/refresh` — 刷新 Token
- `GET /api/v1/admin/audit-logs` — 审计日志
- `GET /api/v1/admin/quotas/{user_id}` — 资源配额

---

### 2.12 gateway（API 网关）

| 职责 | 说明 |
|------|------|
| 统一入口 | 所有 API 通过 gateway 访问 |
| JWT 鉴权 | 解析并校验 Token |
| RBAC 校验 | 根据权限码拦截未授权请求 |
| 限流 | Redis 令牌桶 |
| 路由 | 反向代理到各微服务 |
| 审计 | 注入 traceId，记录请求审计 |
| CORS | 跨域配置 |

**路由规则**：
```
/api/v1/datasets/*       → data-service:8001
/api/v1/feature-*/*      → feature-service:8002
/api/v1/training/*       → training-service:8003
/api/v1/tuning/*         → tuning-service:8004
/api/v1/experiments/*    → experiment-service:8005
/api/v1/models/*         → model-registry:8006
/api/v1/deployments/*    → inference-service:8007
/api/v1/monitor/*        → monitor-service:8008
/api/v1/admin/*          → admin-service:8009
/api/v1/auth/*           → admin-service:8009
```

---

### 2.13 web-ui（前端可视化管理平台）

| 页面 | 功能 |
|------|------|
| 总览仪表盘 | 资源概览、任务统计、GPU 使用率、实时图表 |
| 数据集管理 | 列表、上传、预览、统计图表、版本树 |
| 训练中心 | 任务向导、列表、实时曲线、日志流 |
| 算法库 | 算法浏览、参数说明、选择器 |
| 超参优化 | 试验列表、平行坐标图、重要性、收敛曲线 |
| 实验对比 | 多实验指标表格与图表、混淆矩阵、ROC |
| 模型仓库 | 版本管理、阶段流转、详情 |
| 部署管理 | 发布、灰度、在线测试、A/B 实验 |
| 模型监控 | 漂移趋势、性能监控、告警中心 |
| 系统管理 | 用户、角色、权限、配额、审计 |

---

## 3. 模块间通信矩阵

| 调用方 | 被调用方 | 方式 | 场景 |
|--------|----------|------|------|
| web-ui | gateway | REST/WS/SSE | 所有前端请求 |
| gateway | 各 service | HTTP 代理 | 路由转发 |
| training-service | data-service | REST | 获取数据集 |
| training-service | feature-service | REST | 获取 Pipeline |
| training-service | algorithm-zoo | Python import | 实例化算法 |
| training-service | experiment-service | REST | 记录实验 |
| tuning-service | training-service | REST | 提交训练试验 |
| experiment-service | MLflow | REST/SDK | 实验同步 |
| model-registry | MLflow | REST/SDK | 模型注册 |
| inference-service | model-registry | REST | 加载模型 |
| inference-service | monitor-service | REST | 上报监控 |
| monitor-service | inference-service | REST | 获取预测数据 |
| 所有服务 | platform-common | Python import | 公共能力 |

---

## 4. 模块交付优先级

| 优先级 | 模块 | 阶段 | 依赖 |
|--------|------|------|------|
| P0 | platform-common | 2 | 无 |
| P0 | admin-service (auth) | 2 | platform-common |
| P1 | data-service | 3 | platform-common |
| P1 | feature-service | 3 | platform-common, data-service |
| P1 | algorithm-zoo | 4 | platform-common |
| P1 | training-service | 4 | common, data, feature, algorithm-zoo |
| P2 | tuning-service | 5 | training-service |
| P2 | experiment-service | 5 | training-service, MLflow |
| P2 | model-registry | 6 | experiment-service |
| P2 | inference-service | 6 | model-registry |
| P3 | monitor-service | 7 | inference-service |
| P3 | gateway | 8 | 所有服务 |
| P3 | admin-service (full) | 8 | platform-common |
| P4 | web-ui | 9 | gateway |
| P5 | 测试 + 部署 | 10-11 | 全部 |
