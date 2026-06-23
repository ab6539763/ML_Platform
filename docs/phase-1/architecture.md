# MLOps Platform — 整体架构设计（第一阶段）

## 1. 文档信息

| 项目 | 说明 |
|------|------|
| 文档版本 | v1.0.0 |
| 阶段 | 第一阶段 — 架构设计 |
| 架构风格 | 模块化 Monorepo + 微服务（逻辑拆分，物理可合并部署） |
| 通信协议 | REST（同步）/ WebSocket & SSE（实时）/ Celery（异步任务） |

---

## 2. 架构目标

1. **全生命周期覆盖**：数据 → 特征 → 训练 → 调优 → 实验 → 注册 → 部署 → 监控
2. **统一抽象**：经典 ML（sklearn 风格）与深度学习（PyTorch Lightning）共用训练接口
3. **可观测**：指标、日志、链路追踪、模型漂移与性能衰减告警
4. **企业级安全**：JWT + RBAC、API 限流、审计日志
5. **渐进交付**：每阶段可运行、可测试、可部署

---

## 3. 逻辑架构图（文字描述）

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           用户 / 外部系统                                    │
└───────────────────────────────────┬─────────────────────────────────────────┘
                                    │ HTTPS
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  web-ui (Vue3 + Element Plus + ECharts)                                     │
│  仪表盘 | 数据集 | 训练 | 算法库 | 调优 | 实验 | 模型 | 部署 | 监控 | 管理   │
└───────────────────────────────────┬─────────────────────────────────────────┘
                                    │ REST / WebSocket / SSE
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  gateway (API 网关)                                                          │
│  JWT 鉴权 | RBAC 校验 | 限流 | 路由 | 审计日志注入 | traceId 生成            │
└───────┬─────────┬─────────┬─────────┬─────────┬─────────┬─────────┬────────┘
        │         │         │         │         │         │         │
        ▼         ▼         ▼         ▼         ▼         ▼         ▼
   data-svc  feature-svc train-svc tune-svc  exp-svc  registry  infer-svc
        │         │         │         │         │         │         │
        │         │         ├─────────┴─────────┤         │         │
        │         │         │   algorithm-zoo   │         │         │
        │         │         │  (可插拔算法注册)    │         │         │
        │         │         ▼                   ▼         │         │
        │         │    Celery Workers      MLflow Server   │         │
        │         │    (训练/调优任务)      (实验跟踪)       │         │
        ▼         ▼         ▼                   ▼         ▼         ▼
   monitor-svc  admin-svc  platform-common (共享库：配置/异常/返回体/工具)
        │         │
        └─────────┴──────────────────────────────────────────────────────────┐
                                                                              ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  基础设施层                                                                   │
│  PostgreSQL | Redis | MinIO | Prometheus | Grafana | (可选 Feast)            │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. 系统架构图（Mermaid）

```mermaid
flowchart TB
    subgraph Client["客户端层"]
        UI["web-ui<br/>Vue3 + TS + Element Plus"]
    end

    subgraph GatewayLayer["网关层"]
        GW["gateway<br/>鉴权 / 限流 / 路由 / 审计"]
    end

    subgraph ServiceLayer["业务服务层"]
        DS["data-service<br/>数据集管理"]
        FS["feature-service<br/>特征工程"]
        TS["training-service<br/>训练引擎"]
        TUS["tuning-service<br/>超参优化"]
        ES["experiment-service<br/>实验跟踪"]
        MR["model-registry<br/>模型注册"]
        IS["inference-service<br/>在线推理"]
        MS["monitor-service<br/>模型监控"]
        AS["admin-service<br/>系统管理"]
    end

    subgraph CoreLayer["核心组件层"]
        AZ["algorithm-zoo<br/>算法库"]
        PC["platform-common<br/>公共库"]
        CW["Celery Workers<br/>异步任务"]
        MLF["MLflow<br/>实验 & Registry"]
    end

    subgraph InfraLayer["基础设施层"]
        PG[("PostgreSQL")]
        RD[("Redis")]
        S3[("MinIO")]
        PM["Prometheus"]
        GF["Grafana"]
    end

    UI -->|REST/WS/SSE| GW
    GW --> DS & FS & TS & TUS & ES & MR & IS & MS & AS

    TS --> AZ
    TS --> CW
    TUS --> CW
    TUS --> AZ
    ES --> MLF
    MR --> MLF
    IS --> MR

    DS & FS & TS & TUS & ES & MR & IS & MS & AS --> PC
    DS & FS & TS & MR & IS --> S3
    DS & FS & TS & TUS & ES & MR & IS & MS & AS --> PG
    GW & TS & TUS & IS --> RD
    CW --> RD

    TS & IS & MS & GW --> PM
    PM --> GF
```

---

## 5. 数据流架构

### 5.1 训练流水线数据流

```mermaid
sequenceDiagram
    participant U as 用户 (web-ui)
    participant G as gateway
    participant T as training-service
    participant Q as Celery/Redis
    participant W as Worker
    participant D as data-service
    participant F as feature-service
    participant A as algorithm-zoo
    participant M as MinIO
    participant E as experiment-service
    participant ML as MLflow

    U->>G: 创建训练任务
    G->>T: POST /training/jobs
    T->>D: 获取数据集元数据 & 下载路径
    T->>F: 获取特征 Pipeline 配置
    T->>Q: 投递 Celery 任务
    T-->>U: 返回 job_id (SSE/WS 订阅)

    Q->>W: 消费训练任务
    W->>M: 下载数据集/Checkpoint
    W->>A: 实例化算法 & 训练
    loop 每个 Epoch/Step
        W->>T: 回传 metrics (Redis Pub/Sub)
        T-->>U: SSE 推送 loss/metric 曲线
    end
    W->>M: 上传模型权重 & Artifacts
    W->>E: 记录实验指标
    E->>ML: MLflow log metrics/params/artifacts
    W->>T: 更新任务状态 COMPLETED
```

### 5.2 模型部署与推理数据流

```mermaid
sequenceDiagram
    participant U as 用户
    participant G as gateway
    participant R as model-registry
    participant I as inference-service
    participant M as MinIO
    participant MON as monitor-service

    U->>G: 部署模型 (staging/production)
    G->>R: 流转模型阶段
    G->>I: 创建推理端点
    I->>M: 加载模型权重 (PyTorch/ONNX)
    I-->>U: 返回 endpoint URL

    U->>G: 实时预测请求
    G->>I: POST /predict
    I->>I: 模型推理 (A/B 流量分配)
    I->>MON: 上报预测分布 & 延迟
    I-->>U: 返回预测结果
```

---

## 6. 部署架构

### 6.1 开发环境（Docker Compose）

| 容器 | 端口 | 说明 |
|------|------|------|
| postgres | 5432 | 元数据存储 |
| redis | 6379 | 缓存 + Celery Broker |
| minio | 9000/9001 | 对象存储 |
| mlflow | 5000 | 实验跟踪服务 |
| gateway | 8000 | API 入口 |
| data-service | 8001 | 数据集服务 |
| feature-service | 8002 | 特征服务 |
| training-service | 8003 | 训练 API |
| training-worker | - | Celery GPU/CPU Worker |
| tuning-service | 8004 | 超参优化 |
| experiment-service | 8005 | 实验服务 |
| model-registry | 8006 | 模型注册 |
| inference-service | 8007 | 推理服务 |
| monitor-service | 8008 | 监控服务 |
| admin-service | 8009 | 管理后台 |
| web-ui | 3000 | 前端 |
| prometheus | 9090 | 指标采集 |
| grafana | 3001 | 可视化 |

### 6.2 生产环境（Kubernetes + Helm）

```mermaid
flowchart LR
    subgraph Ingress["Ingress / LoadBalancer"]
        ING["nginx-ingress"]
    end

    subgraph AppNS["namespace: mlops"]
        GW_POD["gateway Deployment"]
        SVC_PODS["各微服务 Deployment"]
        WORKER_POD["training-worker<br/>GPU nodeSelector"]
        INF_POD["inference-service<br/>HPA 自动扩缩"]
    end

    subgraph DataNS["namespace: mlops-data"]
        PG_STS["PostgreSQL StatefulSet"]
        RD_STS["Redis StatefulSet"]
        MINIO_STS["MinIO StatefulSet"]
    end

    subgraph ObsNS["namespace: mlops-obs"]
        PROM["Prometheus"]
        GRAF["Grafana"]
    end

    ING --> GW_POD --> SVC_PODS
    SVC_PODS --> PG_STS & RD_STS & MINIO_STS
    WORKER_POD --> RD_STS
    SVC_PODS --> PROM --> GRAF
```

**GPU 调度策略**：
- `training-worker` 与 `inference-service`（GPU 模式）使用 `nodeSelector: accelerator=nvidia-gpu`
- 通过 Resource Quota 限制每租户 GPU 用量
- Celery 队列分 `cpu` / `gpu` 优先级队列实现资源排队

---

## 7. 安全架构

```mermaid
flowchart TD
    REQ["HTTP 请求"] --> RL["限流中间件<br/>Redis Token Bucket"]
    RL --> JWT["JWT 解析 & 校验"]
    JWT --> RBAC["RBAC 权限校验<br/>user → role → permission"]
    RBAC --> AUDIT["审计日志<br/>traceId + userId + action"]
    AUDIT --> ROUTE["路由到目标服务"]
```

| 层级 | 机制 | 实现位置 |
|------|------|----------|
| 认证 | JWT Bearer Token | gateway + platform-common |
| 授权 | RBAC（角色-权限-资源） | admin-service + gateway 中间件 |
| 限流 | 令牌桶 / 滑动窗口 | gateway (Redis) |
| 审计 | 结构化审计日志 | gateway → PostgreSQL audit_logs |
| 传输 | TLS（生产 Ingress） | K8s Ingress / 反向代理 |
| 密钥 | K8s Secret / 环境变量 | 外置化配置 |

---

## 8. 可观测性架构

| 维度 | 工具 | 采集内容 |
|------|------|----------|
| 指标 | Prometheus | QPS、延迟、错误率、GPU 利用率、队列深度 |
| 可视化 | Grafana | 系统仪表盘 + 模型监控仪表盘 |
| 日志 | structlog + JSON | traceId、userId、service、level、message |
| 链路 | traceId 透传 | gateway 生成，全链路透传 |
| 模型监控 | monitor-service | PSI/KS 漂移、预测分布、性能衰减 |

---

## 9. 工作流编排设计

采用 **自研轻量 DAG 引擎**（基于 Prefect 概念，减少外部依赖）：

```
Pipeline DAG 示例:
  [数据加载] → [数据清洗] → [特征变换] → [训练] → [评估] → [模型注册]
                                    ↘ [超参搜索] ↗
```

- DAG 定义：JSON/YAML 描述节点与依赖
- 执行引擎：Celery 任务链 + Redis 状态机
- 节点类型：`data_load` | `feature_transform` | `train` | `evaluate` | `register` | `deploy`
- 失败策略：重试（指数退避）、跳过、终止
- 幂等性：每个节点携带 `idempotency_key`

---

## 10. 模块间依赖关系

```mermaid
graph TD
    PC[platform-common] --> ALL[所有 Python 服务]
    AZ[algorithm-zoo] --> TS[training-service]
    AZ --> TUS[tuning-service]
    DS[data-service] --> TS
    FS[feature-service] --> TS
    TS --> ES[experiment-service]
    TS --> MR[model-registry]
    TUS --> ES
    MR --> IS[inference-service]
    IS --> MS[monitor-service]
    AS[admin-service] --> GW[gateway]
    PC --> GW
```

**依赖原则**：
- `platform-common` 为唯一底层共享库，禁止服务间循环依赖
- `algorithm-zoo` 为纯算法库，不依赖任何服务
- 服务间通过 REST API 或消息队列通信，禁止直接 import 其他服务的内部模块

---

## 11. API 设计规范

### 11.1 统一返回体

```json
{
  "code": 0,
  "message": "success",
  "data": {},
  "trace_id": "abc-123-def",
  "timestamp": "2026-06-23T08:00:00Z"
}
```

### 11.2 错误码分段

| 范围 | 模块 |
|------|------|
| 0 | 成功 |
| 10000-10999 | 通用错误 |
| 20000-20999 | 认证/授权 |
| 30000-30999 | data-service |
| 31000-31999 | feature-service |
| 32000-32999 | training-service |
| 33000-33999 | tuning-service |
| 34000-34999 | experiment-service |
| 35000-35999 | model-registry |
| 36000-36999 | inference-service |
| 37000-37999 | monitor-service |
| 38000-38999 | admin-service |

### 11.3 版本策略

- URL 前缀：`/api/v1/`
- 向后兼容：新增字段可选，废弃字段保留一个主版本周期

---

## 12. 非功能性需求

| 指标 | 目标 |
|------|------|
| API P99 延迟 | < 500ms（非训练类接口） |
| 训练任务提交 | < 2s 返回 job_id |
| 推理 P99 延迟 | < 200ms（CPU 小模型） |
| 可用性 | 99.9%（生产，不含训练 Worker） |
| 数据持久性 | PostgreSQL + MinIO 双副本（生产） |
| 并发推理 | HPA 水平扩展至 20 Pod |

---

## 13. 分阶段交付映射

| 阶段 | 交付模块 | 可验证闭环 |
|------|----------|------------|
| 1 | 架构设计 + 目录结构 | 文档评审 |
| 2 | platform-common + 鉴权 + DB | 健康检查 API |
| 3 | data-service + feature-service | 上传数据集 + 特征变换 |
| 4 | algorithm-zoo + training-service | 端到端训练 + 实时曲线 |
| 5 | tuning-service + experiment-service | 超参搜索 + MLflow 实验 |
| 6 | model-registry + inference-service | 注册 + 部署 + 预测 |
| 7 | monitor-service | 漂移检测 + 告警 |
| 8 | admin-service + gateway | 全 REST 接口 + RBAC |
| 9 | web-ui | 完整可视化管理 |
| 10 | 测试 | 覆盖率 ≥ 70% |
| 11 | Docker/K8s/CI-CD | 一键部署 |

---

## 14. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| GPU 资源竞争 | 训练排队过长 | Celery 优先级队列 + 租户配额 |
| 大文件上传超时 | 数据集上传失败 | MinIO 分片上传 + 断点续传 |
| MLflow 单点 | 实验数据丢失 | 外部 PostgreSQL 后端 + 定期备份 |
| 模型版本不一致 | 推理结果异常 | model-registry 阶段锁 + checksum 校验 |
| 服务过多运维复杂 | 部署成本高 | Docker Compose 开发合并部署，生产按需拆分 |
