#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ ! -f .env ]; then
  cp .env.example .env
  echo "已从 .env.example 生成 .env，请按需修改密钥与密码。"
fi

docker compose up -d --build
echo "等待后端健康检查..."
sleep 6
docker exec dayumentor-backend python scripts/seed_demo.py
echo "启动完成: http://localhost:8088"
