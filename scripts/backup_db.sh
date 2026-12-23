#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="$(cd "$(dirname "$0")/.." && pwd)/backups"
mkdir -p "$BACKUP_DIR"
TS="$(date +%Y%m%d_%H%M%S)"
OUT="${BACKUP_DIR}/dayumentor_${TS}.sql.gz"

if [ "${1:-compose}" = "k3s" ]; then
  echo "正在备份 K3s 集群 dayumentor/dayumentor-postgres ..."
  kubectl exec -n dayumentor deploy/dayumentor-postgres -- \
    pg_dump -U dayumentor dayumentor | gzip > "$OUT"
else
  echo "正在备份 Docker Compose postgres ..."
  docker exec dayumentor-postgres pg_dump -U "${POSTGRES_USER:-dayumentor}" "${POSTGRES_DB:-dayumentor}" | gzip > "$OUT"
fi

echo "备份完成: $OUT"
