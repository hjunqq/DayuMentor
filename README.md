# 河海大学大禹学院本科生导师抽签系统（DayuMentor）

面向高校教务实际使用的生产级本科生导师随机抽签系统。支持移动端扫码抽签、桌面端专业教务后台、保底名额 + 额外名额安全随机签池、二部图最大流防死锁检查、数据库事务级并发控制、幂等恢复、独立模拟沙箱、学术公文级 Excel 导入导出与 K3s HTTPS 部署。

## 访问地址

- **K3s 线上正式域名**：`https://dayumentor.hydrosim.cn`
  - 学生移动端入口：`https://dayumentor.hydrosim.cn/login`
  - 教务管理员后台：`https://dayumentor.hydrosim.cn/admin/login`
- **本地开发运行**：
  ```powershell
  powershell -ExecutionPolicy Bypass -File scripts/init_and_start.ps1
  ```
- **Docker Compose 部署**：
  ```bash
  cp .env.example .env
  bash scripts/init_and_start.sh
  ```

## 目录结构

```
DayuMentor/
├── backend/              # FastAPI + SQLAlchemy 2.0 + Alembic + 核心算法引擎
│   ├── app/
│   │   ├── api/v1/       # 学生端/管理端/认证/公共 API 路由
│   │   ├── core/         # 配置、数据库、JWT/bcrypt/Fernet、频率限制
│   │   ├── models/       # 13 张 ORM 模型
│   │   ├── schemas/      # Pydantic 校验模型
│   │   └── services/     # 抽签引擎、事务服务、预检查、模拟、Excel、审计、二维码
│   ├── alembic/          # 数据库迁移脚本
│   ├── scripts/          # seed_demo.py 初始化脚本
│   └── tests/            # 10,000轮算法测试、防死锁测试、240+并发压测
├── frontend/             # Vue 3 + TypeScript + Vite + Element Plus
│   ├── public/           # 大禹学院官方院徽 dayu-logo.png 与 favicon.png
│   └── src/views/        # student/ 移动端 & admin/ 桌面后台（含 16×18=288 零滚动大屏）
├── templates/            # 学生/导师标准 Excel 导入模板
├── k8s/                  # K3s 部署清单（PostgreSQL + Backend + Frontend + Ingress TLS）
├── scripts/              # 启动与数据库备份/恢复脚本
├── docs/                 # 需求、架构、算法、API、测试报告、部署、操作手册
├── docker-compose.yml
├── .env.example
└── TASKS.md
```

## 隐私与数据安全

- 真实学生名单、三份原始导师 Excel、`.env` 与数据库文件均已列入 `.gitignore`，严禁提交至代码仓库。
- 在线演示环境（5 专业 / 8 方向 / 192 名学生 / 288 名导师 / 484 席位）全部使用拟真假名脱敏（`is_simulated = true`），保留与真实最终方案 100% 一致的规模、职称、专业分组与上下限结构。
