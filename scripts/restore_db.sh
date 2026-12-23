#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "用法: bash scripts/restore_db.sh <备份文件.sql.gz> [compose|k3s]"
  exit 1
fi

BACKUP_FILE="$1"
MODE="${2:-compose}"

if [ ! -f "$BACKUP_FILE" ]; then
  echo "错误：找不到备份文件 $BACKUP_FILE"
  exit 1
fi

echo "警告：即将从 $BACKUP_FILE 恢复数据库（$MODE），现有数据可能被覆盖！"
if [ "$MODE" = "k3s" ]; then
  gunzip -c "$BACKUP_FILE" | kubectl exec -i -n dayumentor deploy/dayumentor-postgres -- \
    psql -U dayumentor -d dayumentor
else
  gunzip -c "$BACKUP_FILE" | docker exec -i dayumentor-postgres \
    psql -U "${POSTGRES_USER:-dayumentor}" -d "${POSTGRES_DB:-dayumentor}"
fi
echo "恢复完成。"
