# 系统架构设计（architecture.md）

## 1. 总体架构

采用**模块化单体架构**，结构清晰、部署简洁、便于高校教务团队长期维护。无需引入微服务或消息队列。

```mermaid
flowchart TB
    subgraph Client["客户端"]
        Mobile["学生移动端 (微信/iOS/Android)<br/>Vue 3 + TypeScript + 深海鎏金独立UI"]
        AdminWeb["管理员桌面端<br/>Vue 3 + TypeScript + Element Plus<br/>16×18 单屏 288 师零滚动实时大屏"]
    end

    subgraph K3s["K3s 集群 (namespace: dayumentor)"]
        Ingress["Nginx Ingress Controller<br/>TLS: letsencrypt-dns-aliyun<br/>https://dayumentor.hydrosim.cn"]
        FE["Frontend (Nginx 1.27)<br/>静态资源 + /api/ 反向代理"]
        BE["Backend (FastAPI + Uvicorn)<br/>SQLAlchemy 2.0 + Alembic"]
        PG[("PostgreSQL 16<br/>local-path PVC 5Gi")]
    end

    Mobile --> Ingress
    AdminWeb --> Ingress
    Ingress --> FE
    FE -->|/api/, /healthz| BE
    BE --> PG
```

## 2. 后端分层结构（`DayuMentor/backend`）

- `app/core/`：配置管理（`pydantic-settings`）、数据库引擎与会话工厂、JWT/bcrypt/Fernet 安全工具、数据库级登录频率限制、请求 ID 与异常中间件。
- `app/models/`：SQLAlchemy 2.0 ORM 数据表模型（`majors` 含增量字段 `extra_draw_per_student`；`directions` 含 `enforce_group_mutex`；`mentors` 含 `sub_group`；保留历史表结构确保无破坏性增量迁移）。
- `app/schemas/`：Pydantic v2 请求与响应模型，严格校验输入边界。
- `app/services/`：
  - `lottery_engine.py`：纯内存核心抽签算法（CSPRNG `secrets.randbelow`、保底+权重额外签、**签池生成期带上下界 Dinic 分组容量可行性剪枝**、抽签期学生等价类压缩 Dinic 剩余可行性防死锁检查、跨专业分组互斥不放回抽签）。
  - `draw_service.py`：数据库事务级抽签执行、幂等恢复、多抽资格配置（人数+每人增加次数+随机/指定+发布强制锁定）、签池落库与自动失效、统一随机补抽；**接口与服务层禁止指定具体导师（返回 403）**。
  - `precheck_service.py`：发布前 7 项完整性与含分组互斥的全局分配可行性预检查。
  - `simulation_service.py`：与正式数据完全隔离的单次/批量模拟抽签与频数统计。
  - `excel_service.py`：支持三份原始多工作表 Excel 自动识别导入（兼容 `水文/水电/港航/通信/智能/土木/力学/环境`、`dry_run` 预览校验、跨院/同方向同名导师独立编号识别与重复导入幂等更新）、统一模板生成与导入、凭证单导出、6 大公文级排版结果报表导出。
  - `audit_service.py`：只追加审计日志写入与检索。
  - `qrcode_service.py`：活动统一入口二维码生成（PNG Base64）。
- `alembic/versions/`：增量数据库迁移（`b27a10018b63` -> `c48f20029d11` -> `d59a3003ae22` -> `e61b4004bf33`）。
- `scripts/seed_demo.py`：支持 `--upgrade-demo` 非破坏性升级 `is_demo=True` 演示活动至 V4 基线（5 专业 / 8 方向 / 192 生 / 288 脱敏导师 / 484 席位），绝不触碰非演示正式数据。

## 3. 前端双端架构（`DayuMentor/frontend`）

- **学生移动端路由（`/login`、`/home`、`/draw/:directionId`、`/result`）**：独立移动端组件与深海鎏金视觉体系，集成大禹学院真实院徽、8 大方向专属矢量图标（含水利/电信/土木/力学/环境）、3D 函封启封动画、弱网幂等恢复、SHA-256 宏观阳光公示抽屉及原生 Canvas 3× 超采样结果图导出。
- **管理员桌面端路由（`/admin/*`）**：Element Plus 专业中后台布局，移除已废止的“定向备案”入口，增强方向编辑、多抽次数配置、Excel 导入预览确认弹窗、签池分组与不可行原因提示，以及 `16×18=288` 零滚动实时态势大屏。

## 4. 数据库核心约束与隔离

| 维度 | 实现机制 |
|---|---|
| 防一签多抽 | `pool_tickets.status` 行锁更新 + `draw_records.ticket_id` `UNIQUE` |
| 防超额抽签 | `student_direction_tasks` 行锁 + `UNIQUE(activity_id, student_id, direction_id, draw_seq)` |
| 防重复导师 | 内存过滤 + `UNIQUE(activity_id, student_id, mentor_id)` |
| 防跨专业分组冲突 | 签池生成期带下界 Dinic + 抽签期等价类压缩 Dinic 全局剩余可行性校验 |
| 防重复提交/重试 | `idempotency_key` 查重 + `UNIQUE(activity_id, student_id, idempotency_key)` |
| 禁指定具体导师 | 服务层 `create_pre_assignment` 强制返回 `403`，仅允许配置学生额外抽签资格 |
| 名单变更签池同步 | 所有学生/导师增删改导操作统一调用 `invalidate_activity_pools` 置签池待重生成 |
| 正式与模拟隔离 | 模拟抽签仅在内存执行并存入独立 `simulation_runs` 表，不触碰正式签池与结果 |
| 审计不可篡改 | 后端仅暴露 `INSERT` 与 `SELECT`，不提供任何修改/删除审计日志 API |
