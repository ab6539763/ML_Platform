# 第一阶段验证方式

## 1. 阶段目标

第一阶段为**纯设计阶段**，交付物为：
- 完整 Monorepo 目录结构
- 整体架构设计文档
- 数据库 ER 设计（含完整 DDL）
- 技术选型理由
- 模块职责说明

本阶段**不包含可执行代码**，因此验证方式为**文档完整性审查**与**目录结构校验**。

---

## 2. 验证清单

### 2.1 目录结构验证

```bash
# 在项目根目录执行
cd /workspace

# 验证 13 个核心模块目录存在
for dir in platform-common data-service feature-service training-service \
  algorithm-zoo tuning-service experiment-service model-registry \
  inference-service monitor-service admin-service gateway web-ui; do
  if [ -d "$dir" ]; then
    echo "✅ $dir"
  else
    echo "❌ $dir MISSING"
  fi
done

# 验证设计文档存在
for doc in architecture database-er tech-stack module-responsibilities validation; do
  if [ -f "docs/phase-1/${doc}.md" ]; then
    echo "✅ docs/phase-1/${doc}.md"
  else
    echo "❌ docs/phase-1/${doc}.md MISSING"
  fi
done

# 统计目录与文件数量
echo "---"
echo "Total directories: $(find . -type d -not -path './.git/*' | wc -l)"
echo "Total files: $(find . -type f -not -path './.git/*' | wc -l)"
```

**期望结果**：13 个模块目录全部 ✅，5 份设计文档全部 ✅。

### 2.2 架构文档审查

| 检查项 | 文档 | 验证标准 |
|--------|------|----------|
| 逻辑架构图 | architecture.md | 包含 6 层架构描述 |
| Mermaid 图 | architecture.md | ≥ 4 张流程/架构图 |
| 数据流 | architecture.md | 训练 + 推理两条时序图 |
| 部署架构 | architecture.md | Docker Compose + K8s 描述 |
| 安全架构 | architecture.md | JWT + RBAC + 限流 + 审计 |
| 错误码分段 | architecture.md | 10 个模块错误码范围 |
| 分阶段映射 | architecture.md | 11 阶段完整映射 |

### 2.3 数据库 ER 审查

| 检查项 | 文档 | 验证标准 |
|--------|------|----------|
| ER 关系图 | database-er.md | Mermaid erDiagram 完整 |
| Schema 数量 | database-er.md | 9 个 Schema |
| 表数量 | database-er.md | ≥ 25 张表 |
| DDL 完整性 | database-er.md | 每张表有完整 CREATE TABLE |
| 索引策略 | database-er.md | 关键表有索引定义 |
| 初始化数据 | database-er.md | 默认角色 + 权限种子数据 |
| 分区策略 | database-er.md | 时序表分区方案 |

### 2.4 技术选型审查

| 检查项 | 文档 | 验证标准 |
|--------|------|----------|
| 技术栈覆盖 | tech-stack.md | 覆盖用户要求的全部技术 |
| 选型理由 | tech-stack.md | 每项有理由 + 备选方案 |
| 风险评估 | tech-stack.md | ≥ 5 项风险及缓解 |
| 版本策略 | tech-stack.md | 依赖锁定策略明确 |

### 2.5 模块职责审查

| 检查项 | 文档 | 验证标准 |
|--------|------|----------|
| 目录树 | module-responsibilities.md | 完整 Monorepo 树形结构 |
| 模块数量 | module-responsibilities.md | 13 个模块全部描述 |
| API 列表 | module-responsibilities.md | 每模块有核心 API |
| 通信矩阵 | module-responsibilities.md | 模块间通信关系表 |
| 交付优先级 | module-responsibilities.md | P0-P5 优先级排序 |

---

## 3. 自动化验证脚本

将以下脚本保存为 `scripts/verify-phase-1.sh` 并执行：

```bash
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PASS=0
FAIL=0

check_dir() {
  if [ -d "$ROOT/$1" ]; then
    echo "  ✅ $1"
    PASS=$((PASS + 1))
  else
    echo "  ❌ $1"
    FAIL=$((FAIL + 1))
  fi
}

check_file() {
  if [ -f "$ROOT/$1" ]; then
    echo "  ✅ $1"
    PASS=$((PASS + 1))
  else
    echo "  ❌ $1"
    FAIL=$((FAIL + 1))
  fi
}

echo "=== Phase 1 Verification ==="
echo ""
echo "[Modules]"
for d in platform-common data-service feature-service training-service \
  algorithm-zoo tuning-service experiment-service model-registry \
  inference-service monitor-service admin-service gateway web-ui; do
  check_dir "$d"
done

echo ""
echo "[Docs]"
for f in architecture database-er tech-stack module-responsibilities validation; do
  check_file "docs/phase-1/${f}.md"
done

echo ""
echo "[Deploy Dirs]"
for d in deploy/docker deploy/k8s deploy/prometheus deploy/grafana/dashboards helm/mlops-platform/templates; do
  check_dir "$d"
done

echo ""
echo "=== Results: $PASS passed, $FAIL failed ==="
if [ "$FAIL" -gt 0 ]; then
  exit 1
fi
echo "Phase 1 verification PASSED ✅"
```

执行：

```bash
chmod +x scripts/verify-phase-1.sh
./scripts/verify-phase-1.sh
```

---

## 4. 设计评审要点

在进入第二阶段前，请确认以下设计决策：

| # | 决策点 | 当前方案 | 是否需调整 |
|---|--------|----------|------------|
| 1 | 数据库 | 单 PG 实例 + 多 Schema | |
| 2 | 微服务粒度 | 9 个后端服务 + 1 网关 | |
| 3 | 工作流引擎 | 自研轻量 DAG + Celery | |
| 4 | 实验跟踪 | MLflow | |
| 5 | 特征平台 | 先自建，Feast 可选 | |
| 6 | 推理运行时 | FastAPI 自研为主 | |
| 7 | 前端框架 | Vue3 + Element Plus | |
| 8 | GPU 调度 | Celery 队列 + K8s nodeSelector | |

---

## 5. 本阶段不包含的内容

以下内容的验证将在后续阶段进行：

| 验证类型 | 起始阶段 |
|----------|----------|
| 代码 lint (Ruff/Black) | 第二阶段 |
| 类型检查 (mypy) | 第二阶段 |
| 单元测试 (pytest) | 第二阶段起 |
| 集成测试 (testcontainers) | 第三阶段起 |
| Docker Compose 启动 | 第二阶段起 |
| API 冒烟测试 | 第三阶段起 |
| 端到端训练闭环 | 第四阶段 |
| 全链路部署测试 | 第十一阶段 |
| 压力测试 | 第十一阶段 |

---

## 6. 进入第二阶段的条件

- [ ] 本验证脚本全部通过
- [ ] 架构设计评审确认
- [ ] 数据库 ER 设计评审确认
- [ ] 技术选型评审确认
- [ ] 模块划分评审确认
- [ ] 用户确认进入第二阶段

---

## 7. 第二阶段预览

第二阶段将交付：
1. `platform-common` 完整代码（统一返回体、异常、配置、日志）
2. JWT 认证 + RBAC 权限基础
3. SQLAlchemy 2.0 数据库连接 + Alembic 迁移框架
4. 根级 `pyproject.toml` workspace 配置
5. admin-service 基础（用户/角色/登录 API）
6. gateway 骨架（鉴权中间件 + 健康检查）
7. `docker-compose.yml`（PostgreSQL + Redis + MinIO）
8. 可运行的健康检查 API

验证方式将升级为：
```bash
docker compose up -d
curl http://localhost:8000/health
# 期望: {"code":0,"message":"success","data":{"status":"healthy"}}
```
