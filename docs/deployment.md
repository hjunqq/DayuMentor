# 部署与备份恢复说明（deployment.md）

## 1. 线上 K3s 集群生产部署（已上线运行）

- **正式域名**：`https://dayumentor.hydrosim.cn`
  - 学生移动端入口：`https://dayumentor.hydrosim.cn/login`
  - 教务管理后台：`https://dayumentor.hydrosim.cn/admin/login`
- **DNS 记录**：阿里云 DNS A 记录 `dayumentor.hydrosim.cn -> 10.94.137.113`（与 `portal.hydrosim.cn`、`code.hydrosim.cn` 等服务共用同一入口）
- **K3s 命名空间**：`dayumentor`
- **核心资源**：
  - `dayumentor-postgres`：`postgres:16-alpine`，`local-path` 持久化 PVC `5Gi`（`dayumentor-pgdata`）
  - `dayumentor-backend`：`registry.hydrosim.cn/dayumentor/backend:latest`（FastAPI + Alembic 自动迁移 + Uvicorn 2 workers，启动/就绪/存活探针 `/healthz`）
  - `dayumentor-frontend`：`registry.hydrosim.cn/dayumentor/frontend:latest`（Nginx 1.27 静态资源 + `/api/` & `/healthz` 反向代理）
  - `Ingress`：`ingressClassName: nginx`，注解 `cert-manager.io/cluster-issuer: letsencrypt-dns-aliyun`，TLS Secret `dayumentor-tls`
  - `Secret`：`dayumentor-secret`（独立随机生成 `POSTGRES_PASSWORD`、`JWT_SECRET_KEY`、`CREDENTIAL_FERNET_KEY`、`INITIAL_ADMIN_PASSWORD`）与 `registry-pull`

### 1.1 在 K3s 集群内构建与更新镜像（Kaniko）

当开发机未启动 Docker Desktop 时，可直接使用 `k8s/kaniko-build.yaml` 在集群内构建推送镜像：

```bash
# 上传干净构建上下文至 K3s 节点 /tmp/dayumentor-build 后执行
kubectl apply -f k8s/kaniko-build.yaml
kubectl wait --for=condition=complete job/dayumentor-kaniko-build -n dayumentor --timeout=300s
kubectl delete job dayumentor-kaniko-build -n dayumentor
kubectl rollout restart deployment/dayumentor-backend deployment/dayumentor-frontend -n dayumentor
kubectl rollout status deployment/dayumentor-backend -n dayumentor --timeout=120s
kubectl rollout status deployment/dayumentor-frontend -n dayumentor --timeout=60s
```

### 1.2 线上数据初始化（严禁将真实名单写入代码仓库）

通过后台管理界面「导师管理 -> 导入原始 Excel」和「学生管理 -> 导入学生名单」上传正式文件即可。如需命令行初始化，可通过 `kubectl exec -i` 流式传入临时文件，导入完成后立即删除容器内 `/tmp` 文件。

## 2. Docker Compose 单机部署（校内离线备用）

```bash
cp .env.example .env
# 编辑 .env 填入强密钥、管理员密码与 PUBLIC_BASE_URL
bash scripts/init_and_start.sh
```

## 3. 本地开发运行

```powershell
powershell -ExecutionPolicy Bypass -File scripts/init_and_start.ps1
```

默认本地地址：学生端 `http://127.0.0.1:5173/login`，管理端 `http://127.0.0.1:5173/admin/login`，API 文档 `http://127.0.0.1:8000/api/docs`。

## 4. 数据库备份与恢复

### 4.1 K3s 线上集群备份与恢复
```bash
bash scripts/backup_db.sh k3s
# 恢复（谨慎操作，会覆盖现有数据）
bash scripts/restore_db.sh backups/dayumentor_YYYYMMDD_HHMMSS.sql.gz k3s
```

### 4.2 Docker Compose 备份与恢复
```bash
bash scripts/backup_db.sh compose
bash scripts/restore_db.sh backups/dayumentor_YYYYMMDD_HHMMSS.sql.gz compose
```

> **运维建议**：在每次正式抽签“发布锁定前”和“抽签结束导出全部 6 张报表存档后”，务必各执行一次完整数据库备份并离线留存。
