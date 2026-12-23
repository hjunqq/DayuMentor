# API 接口文档（api.md）

基础路径：`/api/v1`  
鉴权方式：`Authorization: Bearer <JWT>`  
通用响应头：`X-Request-ID`（全链路追踪）

## 1. 公共与健康检查接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/healthz` | 服务与数据库连接健康检查 |
| GET | `/api/v1/public/activity` | 获取默认进行中（或 `?slug=` 指定）活动公开信息与时间窗口 |
| GET | `/api/v1/public/fairness` | 阳光抽签宏观公示接口（64 位 SHA-256 封存指纹、各方向保底/额外/总席位与跨组互斥保障说明，不泄露未抽导师个人明细） |
| GET | `/api/v1/public/activities` | 获取可参与的活动简表 |

## 2. 认证接口（`/api/v1/auth`，无统一身份认证）

| 方法 | 路径 | 鉴权 | 说明 |
|---|---|---|---|
| POST | `/api/v1/auth/student/login` | 无 | 学生学号 + 8 位专属验证码登录（含数据库级频率限制） |
| POST | `/api/v1/auth/admin/login` | 无 | 管理员账号密码登录（bcrypt 校验 + 连续失败锁定） |
| POST | `/api/v1/auth/admin/change-password` | Admin | 管理员修改本人密码 |
| GET | `/api/v1/auth/me` | Student/Admin | 获取当前登录态身份 |

## 3. 学生端接口（`/api/v1/student`，须 Student JWT）

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/v1/student/me/overview` | 学生首页：基本信息、活动规则、任务进度及已抽中导师 |
| GET | `/api/v1/student/me/directions/{direction_id}` | 获取某方向抽签页状态及该生已在该方向抽中的记录 |
| POST | `/api/v1/student/draw` | 执行一次抽签（Body: `direction_id`, `idempotency_key`），同一幂等键返回同一结果 |
| GET | `/api/v1/student/me/result` | 获取全部导师分配最终确认单、唯一签号及防伪存证编号 |

## 4. 管理员端接口（`/api/v1/admin`，须 Admin JWT）

### 4.1 工作台、大屏与活动管理
| 方法 | 路径 | 说明 |
|---|---|---|
| GET/POST | `/api/v1/admin/activities` | 活动列表 / 创建活动 |
| GET/PUT | `/api/v1/admin/activities/{id}` | 活动详情 / 编辑 |
| GET | `/api/v1/admin/activities/{id}/dashboard` | 工作台核心统计（含 `extra_draw_per_student`、`extra_quota_mode`） |
| GET | `/api/v1/admin/activities/{id}/live-mentors` | 导师实时动态与 `16×18` 单屏 288 师零滚动大屏数据 |
| GET | `/api/v1/admin/activities/{id}/qrcode` | 生成活动统一入口 URL 与高清二维码 PNG Base64 |
| POST | `/api/v1/admin/activities/{id}/precheck` | 执行 7 项发布前自动预检查（含分组互斥可行性与禁止指定导师校验） |
| POST | `/api/v1/admin/activities/{id}/publish` | 正式发布并锁定规则、多抽资格名单及签池 |
| POST | `/api/v1/admin/activities/{id}/{pause,resume,end,archive}` | 活动状态流转 |
| POST | `/api/v1/admin/activities/{id}/makeup-draw` | 对截止后未完成学生统一执行随机补抽 |

### 4.2 专业与方向管理
| 方法 | 路径 | 说明 |
|---|---|---|
| GET/POST | `/api/v1/admin/activities/{id}/majors` | 查询/新增专业（返回 `extra_draw_per_student` 与持久化 `extra_students` 名单） |
| PUT/DELETE | `/api/v1/admin/majors/{major_id}` | 编辑/删除专业（发布后锁定） |
| PUT | `/api/v1/admin/majors/{major_id}/directions` | 配置专业方向与默认抽签次数（自动失效关联签池） |
| POST | `/api/v1/admin/majors/{major_id}/assign-extra-quota` | 配置额外抽签资格（`direction_id`, `extra_count`, `extra_draw_per_student`, `mode=RANDOM/MANUAL`, `manual_student_ids`） |
| POST | `/api/v1/admin/majors/{major_id}/lock-extra-quota` | 锁定/解锁多抽学生名单（发布后禁止解锁） |
| GET/POST | `/api/v1/admin/activities/{id}/directions` | 查询/新增导师方向 |
| PUT/DELETE | `/api/v1/admin/directions/{direction_id}` | 编辑/删除导师方向（含 `enforce_group_mutex`） |

### 4.3 学生与导师管理（均支持 `dry_run=true` 导入预览校验）
| 方法 | 路径 | 说明 |
|---|---|---|
| GET/POST | `/api/v1/admin/activities/{id}/students` | 查询/新增学生（增删改均自动失效关联签池） |
| PUT/DELETE | `/api/v1/admin/students/{student_id}` | 编辑/删除学生 |
| PUT | `/api/v1/admin/students/{student_id}/tasks/{direction_id}` | 覆盖个别学生某方向默认抽签次数 |
| POST | `/api/v1/admin/activities/{id}/students/import?dry_run=` | Excel 批量预览校验 / 导入学生名单 |
| POST | `/api/v1/admin/activities/{id}/students/generate-codes` | 批量生成/重置个人专属 8 位验证码 |
| GET | `/api/v1/admin/activities/{id}/students/export-codes` | 导出《学生登录凭证分发单.xlsx》 |
| GET/POST | `/api/v1/admin/activities/{id}/mentors` | 分页/按状态筛选/新增导师 |
| PUT/DELETE | `/api/v1/admin/mentors/{mentor_id}` | 编辑导师 `min/max/weight/sub_group`/参与状态 |
| GET | `/api/v1/admin/mentors/{mentor_id}/students` | 查询导师已分配学生名单 |
| POST | `/api/v1/admin/activities/{id}/mentors/import-raw?dry_run=&anonymize_names=` | 上传原始多工作表 Excel（自动识别 8 方向及跨院同名）预览/导入 |
| POST | `/api/v1/admin/activities/{id}/mentors/import-template?dry_run=&anonymize_names=` | 上传标准统一模板 Excel 预览/导入 |
| GET | `/api/v1/admin/templates/{students,mentors}` | 下载学生/导师导入模板 `.xlsx` |

### 4.4 签池、模拟抽签、结果与审计
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/v1/admin/activities/{id}/pools` | 查看各方向签池统计、专业分组汇总及含分组互斥的可行性判定（`infeasible_reason`） |
| GET | `/api/v1/admin/activities/{id}/pools/{direction_id}/tickets` | 查看该方向导师名额生成结果明细 |
| POST | `/api/v1/admin/activities/{id}/pools/generate` | 按方向或全部生成签池（带下界 Dinic 分组约束） |
| POST | `/api/v1/admin/activities/{id}/simulations/run` | 运行独立沙箱模拟（单次/批量） |
| GET | `/api/v1/admin/activities/{id}/simulations` | 查看历史模拟记录 |
| GET | `/api/v1/admin/activities/{id}/results/{by-student,by-mentor,statistics}` | 多视图结果查询 |
| GET | `/api/v1/admin/activities/{id}/exports/{report_type}` | 导出 6 类规范排版 Excel 报表 |
| GET | `/api/v1/admin/audit-logs` | 查询只追加审计日志（无编辑/删除接口） |
| POST | `/api/v1/admin/activities/{id}/pre-assignments` | **已禁用（返回 HTTP 403）**：依据最终规则不允许指定具体导师 |
