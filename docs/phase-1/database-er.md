# MLOps Platform — 数据库 ER 设计（第一阶段）

## 1. 设计原则

1. **单库多 Schema**：开发阶段使用单一 PostgreSQL 实例，按服务划分 Schema（`admin`, `data`, `feature`, `training`, `tuning`, `experiment`, `registry`, `inference`, `monitor`）
2. **UUID 主键**：所有业务表主键使用 `UUID`，便于分布式生成与合并
3. **软删除**：核心实体使用 `deleted_at` 字段实现软删除
4. **审计字段**：`created_at`, `updated_at`, `created_by`, `updated_by` 标准化
5. **外键策略**：同 Schema 内强外键，跨 Schema 使用逻辑外键（UUID 引用）避免迁移耦合

---

## 2. ER 关系总览（Mermaid）

```mermaid
erDiagram
    users ||--o{ user_roles : has
    roles ||--o{ user_roles : has
    roles ||--o{ role_permissions : has
    permissions ||--o{ role_permissions : has
    users ||--o{ audit_logs : generates
    users ||--o{ resource_quotas : owns

    users ||--o{ datasets : creates
    datasets ||--o{ dataset_versions : has
    dataset_versions ||--o{ dataset_statistics : has
    dataset_versions ||--o{ data_quality_reports : has

    users ||--o{ feature_sets : creates
    feature_sets ||--o{ feature_definitions : contains
    feature_sets ||--o{ feature_pipelines : has

    users ||--o{ training_jobs : creates
    training_jobs ||--o{ training_metrics : logs
    training_jobs ||--o{ training_checkpoints : saves
    training_jobs }o--|| datasets : uses
    training_jobs }o--o| feature_pipelines : uses
    training_jobs }o--|| algorithms : uses

    users ||--o{ tuning_studies : creates
    tuning_studies ||--o{ tuning_trials : contains
    tuning_trials }o--o| training_jobs : produces

    users ||--o{ experiments : creates
    experiments ||--o{ experiment_runs : has
    experiment_runs ||--o{ experiment_metrics : logs

    users ||--o{ registered_models : creates
    registered_models ||--o{ model_versions : has
    model_versions ||--o{ model_stage_transitions : tracks

    model_versions ||--o{ deployments : deploys
    deployments ||--o{ deployment_revisions : has
    deployments ||--o{ ab_experiments : configures

    deployments ||--o{ inference_requests : serves
    deployments ||--o{ monitoring_metrics : monitors
    deployments ||--o{ drift_reports : detects
    deployments ||--o{ alerts : triggers
```

---

## 3. Schema: admin（系统管理）

### 3.1 users — 用户表

```sql
CREATE TABLE admin.users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username        VARCHAR(64) NOT NULL UNIQUE,
    email           VARCHAR(256) NOT NULL UNIQUE,
    password_hash   VARCHAR(256) NOT NULL,
    full_name       VARCHAR(128),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    is_superuser    BOOLEAN NOT NULL DEFAULT FALSE,
    last_login_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);

CREATE INDEX idx_users_username ON admin.users(username) WHERE deleted_at IS NULL;
CREATE INDEX idx_users_email ON admin.users(email) WHERE deleted_at IS NULL;
```

### 3.2 roles — 角色表

```sql
CREATE TABLE admin.roles (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(64) NOT NULL UNIQUE,
    description TEXT,
    is_system   BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 3.3 permissions — 权限表

```sql
CREATE TABLE admin.permissions (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code        VARCHAR(128) NOT NULL UNIQUE,
    name        VARCHAR(128) NOT NULL,
    resource    VARCHAR(64) NOT NULL,
    action      VARCHAR(32) NOT NULL,
    description TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 3.4 user_roles — 用户角色关联

```sql
CREATE TABLE admin.user_roles (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES admin.users(id),
    role_id    UUID NOT NULL REFERENCES admin.roles(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, role_id)
);
```

### 3.5 role_permissions — 角色权限关联

```sql
CREATE TABLE admin.role_permissions (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    role_id       UUID NOT NULL REFERENCES admin.roles(id),
    permission_id UUID NOT NULL REFERENCES admin.permissions(id),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(role_id, permission_id)
);
```

### 3.6 resource_quotas — 资源配额

```sql
CREATE TABLE admin.resource_quotas (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id           UUID NOT NULL REFERENCES admin.users(id),
    max_gpu_hours     DECIMAL(10,2) NOT NULL DEFAULT 100.0,
    used_gpu_hours    DECIMAL(10,2) NOT NULL DEFAULT 0.0,
    max_storage_gb    DECIMAL(10,2) NOT NULL DEFAULT 50.0,
    used_storage_gb   DECIMAL(10,2) NOT NULL DEFAULT 0.0,
    max_concurrent_jobs INTEGER NOT NULL DEFAULT 5,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id)
);
```

### 3.7 audit_logs — 审计日志

```sql
CREATE TABLE admin.audit_logs (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trace_id      VARCHAR(64) NOT NULL,
    user_id       UUID REFERENCES admin.users(id),
    action        VARCHAR(64) NOT NULL,
    resource_type VARCHAR(64) NOT NULL,
    resource_id   UUID,
    method        VARCHAR(16),
    path          VARCHAR(512),
    status_code   INTEGER,
    ip_address    INET,
    user_agent    TEXT,
    request_body  JSONB,
    response_body JSONB,
    duration_ms   INTEGER,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_trace_id ON admin.audit_logs(trace_id);
CREATE INDEX idx_audit_logs_user_id ON admin.audit_logs(user_id);
CREATE INDEX idx_audit_logs_created_at ON admin.audit_logs(created_at);
```

---

## 4. Schema: data（数据集管理）

### 4.1 datasets — 数据集

```sql
CREATE TABLE data.datasets (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name         VARCHAR(256) NOT NULL,
    description  TEXT,
    format       VARCHAR(32) NOT NULL,  -- csv, parquet, json, image_folder
    tags         JSONB DEFAULT '[]',
    created_by   UUID NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at   TIMESTAMPTZ
);

CREATE INDEX idx_datasets_name ON data.datasets(name) WHERE deleted_at IS NULL;
CREATE INDEX idx_datasets_created_by ON data.datasets(created_by);
```

### 4.2 dataset_versions — 数据集版本

```sql
CREATE TABLE data.dataset_versions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id      UUID NOT NULL REFERENCES data.datasets(id),
    version         VARCHAR(32) NOT NULL,
    storage_path    VARCHAR(1024) NOT NULL,
    file_size_bytes BIGINT NOT NULL DEFAULT 0,
    row_count       BIGINT,
    column_count    INTEGER,
    schema_json     JSONB,
    checksum        VARCHAR(128),
    parent_version_id UUID REFERENCES data.dataset_versions(id),
    status          VARCHAR(32) NOT NULL DEFAULT 'pending',  -- pending, processing, ready, failed
    created_by      UUID NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(dataset_id, version)
);

CREATE INDEX idx_dataset_versions_dataset_id ON data.dataset_versions(dataset_id);
```

### 4.3 dataset_statistics — 数据集统计

```sql
CREATE TABLE data.dataset_statistics (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_version_id  UUID NOT NULL REFERENCES data.dataset_versions(id),
    column_stats        JSONB NOT NULL,  -- 每列: dtype, null_count, min, max, mean, std, distribution
    correlation_matrix  JSONB,
    summary             JSONB,
    computed_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 4.4 data_quality_reports — 数据质量报告

```sql
CREATE TABLE data.data_quality_reports (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_version_id  UUID NOT NULL REFERENCES data.dataset_versions(id),
    overall_score       DECIMAL(5,2),
    issues              JSONB NOT NULL,  -- [{type, column, severity, message, count}]
    recommendations     JSONB,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 5. Schema: feature（特征工程）

### 5.1 feature_sets — 特征集

```sql
CREATE TABLE feature.feature_sets (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name         VARCHAR(256) NOT NULL,
    description  TEXT,
    entity_key   VARCHAR(128),
    created_by   UUID NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at   TIMESTAMPTZ
);
```

### 5.2 feature_definitions — 特征定义

```sql
CREATE TABLE feature.feature_definitions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    feature_set_id  UUID NOT NULL REFERENCES feature.feature_sets(id),
    name            VARCHAR(128) NOT NULL,
    dtype           VARCHAR(32) NOT NULL,
    description     TEXT,
    transformation  JSONB,  -- 变换配置
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(feature_set_id, name)
);
```

### 5.3 feature_pipelines — 特征 Pipeline

```sql
CREATE TABLE feature.feature_pipelines (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(256) NOT NULL,
    feature_set_id  UUID REFERENCES feature.feature_sets(id),
    dataset_version_id UUID,  -- 逻辑外键 → data.dataset_versions
    steps           JSONB NOT NULL,  -- [{name, type, params}]
    version         VARCHAR(32) NOT NULL DEFAULT 'v1',
    status          VARCHAR(32) NOT NULL DEFAULT 'draft',
    artifact_path   VARCHAR(1024),
    created_by      UUID NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 6. Schema: training（训练引擎）

### 6.1 algorithms — 算法元数据（同步自 algorithm-zoo 注册）

```sql
CREATE TABLE training.algorithms (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(128) NOT NULL UNIQUE,
    display_name    VARCHAR(256) NOT NULL,
    category        VARCHAR(64) NOT NULL,  -- classic, cnn, rnn, transformer, autoencoder
    framework       VARCHAR(32) NOT NULL,  -- sklearn, pytorch, xgboost, lightgbm
    description     TEXT,
    parameter_schema JSONB NOT NULL,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 6.2 training_jobs — 训练任务

```sql
CREATE TABLE training.training_jobs (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                  VARCHAR(256) NOT NULL,
    algorithm_id          UUID NOT NULL REFERENCES training.algorithms(id),
    dataset_version_id    UUID NOT NULL,
    feature_pipeline_id   UUID,
    hyperparameters       JSONB NOT NULL DEFAULT '{}',
    resource_config       JSONB NOT NULL DEFAULT '{"gpu_count": 0, "cpu_cores": 2, "memory_gb": 4}',
    status                VARCHAR(32) NOT NULL DEFAULT 'pending',
    -- pending, queued, running, paused, completed, failed, cancelled
    celery_task_id        VARCHAR(256),
    progress              DECIMAL(5,2) DEFAULT 0.0,
    current_epoch         INTEGER DEFAULT 0,
    total_epochs          INTEGER,
    error_message         TEXT,
    output_model_path     VARCHAR(1024),
    experiment_run_id     UUID,
    idempotency_key       VARCHAR(128) UNIQUE,
    created_by            UUID NOT NULL,
    started_at            TIMESTAMPTZ,
    completed_at          TIMESTAMPTZ,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_training_jobs_status ON training.training_jobs(status);
CREATE INDEX idx_training_jobs_created_by ON training.training_jobs(created_by);
```

### 6.3 training_metrics — 训练指标（时序）

```sql
CREATE TABLE training.training_metrics (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    training_job_id UUID NOT NULL REFERENCES training.training_jobs(id),
    epoch           INTEGER,
    step            INTEGER,
    metric_name     VARCHAR(64) NOT NULL,
    metric_value    DOUBLE PRECISION NOT NULL,
    recorded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_training_metrics_job_epoch ON training.training_metrics(training_job_id, epoch);
CREATE INDEX idx_training_metrics_job_name ON training.training_metrics(training_job_id, metric_name);
```

### 6.4 training_checkpoints — 训练检查点

```sql
CREATE TABLE training.training_checkpoints (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    training_job_id UUID NOT NULL REFERENCES training.training_jobs(id),
    epoch           INTEGER NOT NULL,
    step            INTEGER,
    storage_path    VARCHAR(1024) NOT NULL,
    metrics_snapshot JSONB,
    is_best         BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 7. Schema: tuning（超参优化）

### 7.1 tuning_studies — 调优研究

```sql
CREATE TABLE tuning.tuning_studies (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(256) NOT NULL,
    algorithm_id        UUID NOT NULL,
    dataset_version_id  UUID NOT NULL,
    search_space        JSONB NOT NULL,
    sampler             VARCHAR(32) NOT NULL DEFAULT 'tpe',  -- grid, random, tpe
    direction           VARCHAR(16) NOT NULL DEFAULT 'maximize',
    n_trials            INTEGER NOT NULL DEFAULT 20,
    n_parallel          INTEGER NOT NULL DEFAULT 1,
    pruner              VARCHAR(32),  -- median, hyperband
    objective_metric    VARCHAR(64) NOT NULL DEFAULT 'val_accuracy',
    status              VARCHAR(32) NOT NULL DEFAULT 'pending',
    best_trial_id       UUID,
    best_value          DOUBLE PRECISION,
    created_by          UUID NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 7.2 tuning_trials — 调优试验

```sql
CREATE TABLE tuning.tuning_trials (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    study_id        UUID NOT NULL REFERENCES tuning.tuning_studies(id),
    trial_number    INTEGER NOT NULL,
    params          JSONB NOT NULL,
    value           DOUBLE PRECISION,
    state           VARCHAR(32) NOT NULL DEFAULT 'running',
    training_job_id UUID,
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(study_id, trial_number)
);
```

---

## 8. Schema: experiment（实验跟踪）

### 8.1 experiments — 实验

```sql
CREATE TABLE experiment.experiments (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(256) NOT NULL,
    description     TEXT,
    mlflow_experiment_id VARCHAR(64),
    tags            JSONB DEFAULT '{}',
    created_by      UUID NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 8.2 experiment_runs — 实验运行

```sql
CREATE TABLE experiment.experiment_runs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    experiment_id   UUID NOT NULL REFERENCES experiment.experiments(id),
    mlflow_run_id   VARCHAR(64),
    training_job_id UUID,
    status          VARCHAR(32) NOT NULL DEFAULT 'running',
    params          JSONB DEFAULT '{}',
    tags            JSONB DEFAULT '{}',
    artifact_uri    VARCHAR(1024),
    started_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ended_at        TIMESTAMPTZ
);
```

### 8.3 experiment_metrics — 实验指标

```sql
CREATE TABLE experiment.experiment_metrics (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id          UUID NOT NULL REFERENCES experiment.experiment_runs(id),
    key             VARCHAR(128) NOT NULL,
    value           DOUBLE PRECISION NOT NULL,
    step            INTEGER DEFAULT 0,
    recorded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_experiment_metrics_run_key ON experiment.experiment_metrics(run_id, key);
```

---

## 9. Schema: registry（模型注册）

### 9.1 registered_models — 注册模型

```sql
CREATE TABLE registry.registered_models (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(256) NOT NULL UNIQUE,
    description     TEXT,
    task_type       VARCHAR(64),  -- classification, regression, clustering, nlp, cv
    framework       VARCHAR(32) NOT NULL,
    mlflow_model_name VARCHAR(256),
    tags            JSONB DEFAULT '{}',
    created_by      UUID NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 9.2 model_versions — 模型版本

```sql
CREATE TABLE registry.model_versions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id            UUID NOT NULL REFERENCES registry.registered_models(id),
    version             VARCHAR(32) NOT NULL,
    stage               VARCHAR(32) NOT NULL DEFAULT 'none',
    -- none, staging, production, archived
    storage_path        VARCHAR(1024) NOT NULL,
    onnx_path           VARCHAR(1024),
    metrics             JSONB DEFAULT '{}',
    parameters          JSONB DEFAULT '{}',
    signature           JSONB,  -- input/output schema
    checksum            VARCHAR(128),
    mlflow_version      VARCHAR(64),
    training_job_id     UUID,
    experiment_run_id   UUID,
    description         TEXT,
    created_by          UUID NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(model_id, version)
);

CREATE INDEX idx_model_versions_stage ON registry.model_versions(stage);
```

### 9.3 model_stage_transitions — 阶段流转记录

```sql
CREATE TABLE registry.model_stage_transitions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_version_id UUID NOT NULL REFERENCES registry.model_versions(id),
    from_stage      VARCHAR(32) NOT NULL,
    to_stage        VARCHAR(32) NOT NULL,
    reason          TEXT,
    transitioned_by UUID NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 10. Schema: inference（在线推理）

### 10.1 deployments — 部署

```sql
CREATE TABLE inference.deployments (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(256) NOT NULL UNIQUE,
    model_version_id UUID NOT NULL,
    runtime         VARCHAR(32) NOT NULL DEFAULT 'pytorch',  -- pytorch, onnx, torchserve
    status          VARCHAR(32) NOT NULL DEFAULT 'creating',
    endpoint_url    VARCHAR(512),
    replicas        INTEGER NOT NULL DEFAULT 1,
    resource_config JSONB DEFAULT '{}',
    created_by      UUID NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 10.2 deployment_revisions — 部署版本（灰度）

```sql
CREATE TABLE inference.deployment_revisions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    deployment_id   UUID NOT NULL REFERENCES inference.deployments(id),
    model_version_id UUID NOT NULL,
    traffic_weight  DECIMAL(5,2) NOT NULL DEFAULT 100.0,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    revision_number INTEGER NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(deployment_id, revision_number)
);
```

### 10.3 ab_experiments — A/B 实验

```sql
CREATE TABLE inference.ab_experiments (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(256) NOT NULL,
    deployment_id   UUID NOT NULL REFERENCES inference.deployments(id),
    variant_a_version_id UUID NOT NULL,
    variant_b_version_id UUID NOT NULL,
    traffic_split   DECIMAL(5,2) NOT NULL DEFAULT 50.0,
    status          VARCHAR(32) NOT NULL DEFAULT 'active',
    metrics         JSONB DEFAULT '{}',
    started_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ended_at        TIMESTAMPTZ,
    created_by      UUID NOT NULL
);
```

### 10.4 inference_requests — 推理请求日志（采样）

```sql
CREATE TABLE inference.inference_requests (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    deployment_id   UUID NOT NULL REFERENCES inference.deployments(id),
    model_version_id UUID NOT NULL,
    latency_ms      INTEGER NOT NULL,
    status_code     INTEGER NOT NULL,
    input_hash      VARCHAR(64),
    prediction      JSONB,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_inference_requests_deployment ON inference.inference_requests(deployment_id, created_at);
```

---

## 11. Schema: monitor（模型监控）

### 11.1 monitoring_metrics — 监控指标

```sql
CREATE TABLE monitor.monitoring_metrics (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    deployment_id   UUID NOT NULL,
    metric_type     VARCHAR(64) NOT NULL,  -- latency, qps, error_rate, prediction_distribution
    metric_value    DOUBLE PRECISION NOT NULL,
    labels          JSONB DEFAULT '{}',
    recorded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_monitoring_metrics_deployment ON monitor.monitoring_metrics(deployment_id, metric_type, recorded_at);
```

### 11.2 drift_reports — 漂移报告

```sql
CREATE TABLE monitor.drift_reports (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    deployment_id   UUID NOT NULL,
    drift_type      VARCHAR(32) NOT NULL,  -- data_drift, concept_drift, prediction_drift
    method          VARCHAR(32) NOT NULL,  -- psi, ks
    overall_score   DOUBLE PRECISION NOT NULL,
    feature_scores  JSONB,
    is_drifted      BOOLEAN NOT NULL DEFAULT FALSE,
    threshold       DOUBLE PRECISION NOT NULL DEFAULT 0.2,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 11.3 alerts — 告警

```sql
CREATE TABLE monitor.alerts (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    deployment_id   UUID,
    alert_type      VARCHAR(64) NOT NULL,
    severity        VARCHAR(16) NOT NULL,  -- info, warning, critical
    title           VARCHAR(256) NOT NULL,
    message         TEXT NOT NULL,
    status          VARCHAR(32) NOT NULL DEFAULT 'firing',  -- firing, resolved, silenced
    labels          JSONB DEFAULT '{}',
    fired_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ
);

CREATE INDEX idx_alerts_status ON monitor.alerts(status, fired_at);
```

---

## 12. 初始化数据

### 12.1 默认角色

```sql
INSERT INTO admin.roles (name, description, is_system) VALUES
    ('admin', '系统管理员，拥有全部权限', TRUE),
    ('ml_engineer', '机器学习工程师，可管理数据集、训练、部署', TRUE),
    ('data_scientist', '数据科学家，可管理数据集、实验、调优', TRUE),
    ('viewer', '只读用户，仅可查看', TRUE);
```

### 12.2 默认权限（节选）

```sql
INSERT INTO admin.permissions (code, name, resource, action) VALUES
    ('dataset:read', '查看数据集', 'dataset', 'read'),
    ('dataset:write', '管理数据集', 'dataset', 'write'),
    ('training:read', '查看训练任务', 'training', 'read'),
    ('training:write', '创建训练任务', 'training', 'write'),
    ('training:manage', '管理训练任务（中断/恢复）', 'training', 'manage'),
    ('model:read', '查看模型', 'model', 'read'),
    ('model:write', '注册模型', 'model', 'write'),
    ('model:deploy', '部署模型', 'model', 'deploy'),
    ('deploy:read', '查看部署', 'deploy', 'read'),
    ('deploy:write', '管理部署', 'deploy', 'write'),
    ('monitor:read', '查看监控', 'monitor', 'read'),
    ('admin:read', '查看系统管理', 'admin', 'read'),
    ('admin:write', '管理系统', 'admin', 'write');
```

---

## 13. 索引策略总结

| 表 | 索引类型 | 用途 |
|----|----------|------|
| training_metrics | (job_id, epoch) | 训练曲线查询 |
| inference_requests | (deployment_id, created_at) | 推理日志时间范围查询 |
| monitoring_metrics | (deployment_id, metric_type, recorded_at) | 监控趋势图 |
| audit_logs | (created_at) | 审计日志分页 |
| 所有 status 字段 | B-tree | 状态过滤 |

---

## 14. 分区策略（生产扩展）

- `training_metrics`：按月 RANGE 分区（`recorded_at`）
- `inference_requests`：按周 RANGE 分区，保留 90 天
- `audit_logs`：按月分区，保留 365 天
- `monitoring_metrics`：按日分区，保留 180 天
