import json
from typing import Any
from sqlalchemy.orm import Session

from app.models.entities import AuditLog


def log_audit(
    db: Session,
    *,
    activity_id: int | None,
    actor_type: str,
    actor_id: int | None,
    actor_name: str,
    action: str,
    target_type: str = "",
    target_id: str | int = "",
    request_id: str = "",
    ip_address: str = "",
    detail: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        activity_id=activity_id,
        actor_type=actor_type,
        actor_id=actor_id,
        actor_name=actor_name[:128],
        action=action[:64],
        target_type=target_type[:64],
        target_id=str(target_id)[:64],
        request_id=request_id[:64],
        ip_address=(ip_address or "")[:64],
        detail_json=json.dumps(detail or {}, ensure_ascii=False, default=str),
    )
    db.add(entry)
    db.flush()
    return entry
