# MLOps Platform — 技术选型理由（第一阶段）

## 1. 总览

| 层级 | 技术 | 版本 | 选型结论 |
|------|------|------|----------|
| 语言 | Python | 3.11 | 机器学习生态最成熟 |
| 深度学习 | PyTorch + Lightning | 2.x | 灵活性与工程化兼顾 |
| 经典 ML | sklearn / XGBoost / LightGBM | latest stable | 覆盖主流场景 |
| Web 框架 | FastAPI | 0.110+ | 异步 + 自动 OpenAPI |
| 任务队列 | Celery + Redis | 5.x / 7.x | 成熟异步任务方案 |
| ORM | SQLAlchemy 2.0 + Alembic | 2.0 | 类型安全 + 迁移管理 |
| 校验 | Pydantic v2 | 2.x | 高性能数据校验 |
| 实验跟踪 | MLflow | 2.x | 行业标准 |
| 超参优化 | Optuna | 3.x | TPE/剪枝/并行 |
| 前端 | Vue3 + TS + Element Plus | 3.x | 企业后台首选 |
| 数据库 | PostgreSQL | 16 | 可靠 JSONB + 事务 |
| 对象存储 | MinIO | latest | S3 兼容、自托管 |
| 监控 | Prometheus + Grafana | latest | 云原生标准 |
| 部署 | Docker + K8s + Helm | - | 开发生产一致 |

---

## 2. 算法与训练层

### 2.1 Python 3.11

**选择理由**：
- 机器学习库对 3.11 支持成熟，性能较 3.10 提升约 10-25%
- `tomllib` 内置支持，简化配置管理
- 类型注解增强（`Self`, `TypeAlias`）利于 mypy 静态检查

**备选方案**：Python 3.12 — 部分科学计算库兼容性仍在追赶，3.11 更稳妥。

### 2.2 PyTorch 2.x + PyTorch Lightning

**选择理由**：
- PyTorch 2.x `torch.compile` 提供显著推理/训练加速
- Lightning 封装训练循环、DDP、Checkpoint、日志，减少样板代码
- 统一 `LightningModule` 接口便于 algorithm-zoo 插件化

**备选方案**：纯 PyTorch — 训练循环重复代码多；TensorFlow — 生态活跃度下降。

### 2.3 scikit-learn + XGBoost + LightGBM

**选择理由**：
- sklearn 覆盖预处理、经典模型、评估指标
- XGBoost/LightGBM 在表格数据竞赛和工业场景中表现优异
- 三者 API 风格一致，便于统一 `ClassicTrainer` 抽象

### 2.4 Pandas + NumPy + Polars

**选择理由**：
- Pandas：生态最广，数据预览与统计分析首选
- NumPy：底层数值计算基础
- Polars：大数据集（>1GB）高性能处理，Lazy API 适合 ETL

**策略**：默认 Pandas，超过阈值（可配置）自动切换 Polars。

### 2.5 Optuna

**选择理由**：
- 支持 TPE（贝叶斯）、Grid、Random 采样器
- 内置 Median/Hyperband Pruner 实现早停
- 与 PyTorch Lightning 集成成熟（`PyTorchLightningPruningCallback`）
- 支持分布式并行试验

**备选方案**：Ray Tune — 功能强大但引入 Ray 集群复杂度较高，作为可选扩展。

### 2.6 MLflow

**选择理由**：
- 实验跟踪 + Model Registry 一体化
- 支持 PyTorch/sklearn/XGBoost 等多种 flavor
- PostgreSQL 后端存储，生产可靠
- 社区生态成熟，团队学习成本低

---

## 3. 后端服务层

### 3.1 FastAPI

**选择理由**：
- 原生 async/await，适合 I/O 密集 API（数据集元数据、实验查询）
- 自动生成 OpenAPI 3.0 文档，前后端协作高效
- Pydantic v2 深度集成，请求/响应校验开箱即用
- 性能接近 Node.js/Go，远超 Flask/Django REST

### 3.2 Celery + Redis

**选择理由**：
- 训练/调优任务耗时分钟到小时级，必须异步化
- Celery 支持任务重试、优先级队列、Chord/Chain 编排
- Redis 同时作为 Broker + Result Backend + 缓存 + Pub/Sub（实时指标）
- 减少中间件种类，降低运维复杂度

**备选方案**：RQ — 功能较弱；Kafka — 过重，适合事件流而非任务队列。

### 3.3 自研 DAG 引擎 vs Prefect

**选择理由（自研轻量 DAG）**：
- 平台已有 Celery 任务链能力，无需引入额外编排服务
- 训练流水线节点类型固定且有限，自研 DAG 足够
- 减少部署依赖，降低资源占用

**Prefect 作为备选**：若后续流水线复杂度激增（>20 种节点类型），可迁移至 Prefect 2.x。

### 3.4 SQLAlchemy 2.0 + Alembic

**选择理由**：
- SQLAlchemy 2.0 全面类型注解，mypy 友好
- Alembic 版本化迁移，多服务 Schema 独立管理
- 支持 async session（`asyncpg` 驱动）

### 3.5 Pydantic v2

**选择理由**：
- Rust 核心，校验性能提升 5-50x
- `model_validator` / `field_validator` 表达力强
- 与 FastAPI 无缝集成

---

## 4. 存储与中间件

### 4.1 PostgreSQL

**选择理由**：
- JSONB 适合存储超参、特征 Schema、指标快照等半结构化数据
- 事务 ACID 保障元数据一致性
- 分区表支持时序指标数据
- MLflow 原生支持 PostgreSQL 后端

**备选方案**：MySQL — JSON 支持较弱；MongoDB — 缺乏事务保障。

### 4.2 Redis

**选择理由**：
- Celery Broker/Backend
- JWT 黑名单 / 限流计数器
- 训练指标 Pub/Sub 实时推送
- 热点数据缓存（算法列表、数据集元数据）

### 4.3 MinIO

**选择理由**：
- S3 兼容 API，代码无需绑定特定云厂商
- 自托管，开发/测试/生产统一接口
- 支持分片上传，适合 GB 级数据集和模型权重
- 可与 MLflow Artifact Store 集成

**生产扩展**：可无缝切换至 AWS S3 / 阿里云 OSS，仅改 endpoint 配置。

### 4.4 Feast（可选）

**选择理由**：
- 特征商店标准方案，支持离线/在线特征Serving
- 第一阶段不强制引入，feature-service 先用 PostgreSQL + MinIO 存储
- 后续按需集成，接口已预留

---

## 5. 安全与鉴权

### 5.1 JWT + RBAC

**选择理由**：
- JWT 无状态，适合微服务架构，gateway 统一校验
- RBAC 模型成熟，满足企业权限管理需求
- Refresh Token 机制保障安全性

**实现方案**：
- Access Token 有效期 30 分钟
- Refresh Token 有效期 7 天，存储 Redis
- 权限码格式：`resource:action`（如 `dataset:write`）

### 5.2 API 限流

**选择理由**：
- Redis 令牌桶算法，gateway 层统一限流
- 默认：100 req/min/user，推理接口 1000 req/min
- 防止训练任务恶意提交导致资源耗尽

---

## 6. 可观测性

### 6.1 Prometheus + Grafana

**选择理由**：
- Kubernetes 生态标准监控方案
- FastAPI / Celery 均有成熟 exporter
- Grafana 仪表盘支持 ECharts 类似的可视化能力
- 告警规则可对接 monitor-service

### 6.2 结构化日志

**选择理由**：
- `structlog` 输出 JSON 格式，便于 ELK/Loki 采集
- 全链路 `traceId` 透传，快速定位跨服务问题

---

## 7. 前端

### 7.1 Vue3 + TypeScript + Element Plus + Vite

**选择理由**：
- Vue3 Composition API + `<script setup>` 开发效率高
- TypeScript 保障大型项目类型安全
- Element Plus 提供完整企业后台组件（表格、表单、对话框、树）
- Vite 极速 HMR，开发体验优秀

### 7.2 Pinia

**选择理由**：
- Vue3 官方推荐状态管理，替代 Vuex
- TypeScript 支持好，模块化 Store 设计

### 7.3 ECharts

**选择理由**：
- 训练曲线、混淆矩阵、ROC、平行坐标图（超参可视化）全覆盖
- 大数据量渲染性能好
- 中文文档完善

---

## 8. 模型服务化

### 8.1 自研 FastAPI 推理服务（主）

**选择理由**：
- 与平台技术栈统一，部署简单
- 支持 PyTorch 原生推理 + ONNX Runtime 加速
- 灵活实现 A/B 测试、灰度发布逻辑

### 8.2 ONNX Runtime

**选择理由**：
- 跨平台推理加速，CPU 场景性能提升 2-5x
- 支持 PyTorch → ONNX 导出
- 生产环境降低 GPU 依赖

### 8.3 TorchServe（备选）

**选择理由**：
- PyTorch 官方模型服务框架
- 支持批处理、模型版本热切换
- 作为高吞吐场景备选，第一版不默认启用

---

## 9. 部署

### 9.1 Docker + Docker Compose

**选择理由**：
- 开发环境一键启动全部依赖
- 多阶段 Dockerfile 区分 CPU/GPU 镜像，减小体积
- 环境一致性保障

### 9.2 Kubernetes + Helm

**选择理由**：
- 生产级编排，支持 GPU 节点调度（`nvidia.com/gpu`）
- HPA 自动扩缩推理服务
- Helm Chart 参数化 dev/test/prod 多环境
- ConfigMap/Secret 外置化配置

### 9.3 GitHub Actions CI/CD

**选择理由**：
- 与代码仓库天然集成
- 流水线：lint → test → build → push → deploy
- 支持 matrix 构建 CPU/GPU 镜像

---

## 10. 工程规范工具链

| 工具 | 用途 | 理由 |
|------|------|------|
| Ruff | Lint + Import 排序 | 极快，替代 Flake8 + isort |
| Black | 代码格式化 | 统一风格，无争议 |
| mypy | 静态类型检查 | 严格类型注解保障 |
| pytest | 单元/集成测试 | .fixture 丰富，插件生态好 |
| testcontainers | 集成测试 | 真实 PG/Redis/MinIO 容器 |
| pre-commit | Git 钩子 | 提交前自动 lint/format |

---

## 11. 技术风险评估

| 技术 | 风险 | 等级 | 缓解 |
|------|------|------|------|
| Celery GPU 任务 | Worker 崩溃丢任务 | 中 | acks_late + 任务幂等键 |
| MLflow 版本升级 | API  Breaking Change | 低 | 锁定 minor 版本 |
| MinIO 单节点 | 数据丢失 | 中(生产) | 生产启用分布式模式 |
| PyTorch CUDA 版本 | 驱动不兼容 | 中 | Docker 镜像固定 CUDA 版本 |
| 微服务数量多 | 运维复杂 | 中 | 开发环境合并部署 |

---

## 12. 版本锁定策略

- **精确锁定**：Python 运行时、CUDA、PostgreSQL major 版本
- **兼容锁定**：PyTorch、FastAPI、Vue major 版本（`^` 范围）
- **浮动锁定**：Ruff、Black 等开发工具（latest）
- 所有依赖写入 `pyproject.toml`，通过 `uv` 或 `pip-tools` 生成 lock 文件
