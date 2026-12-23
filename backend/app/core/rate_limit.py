from app.core.config import settings
from app.core.security import utcnow
from datetime import timedelta
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import AuthAttempt


def check_ip_rate_limit(db: Session, ip_address: str, scope: str) -> bool:
    """检查 IP 在窗口期内的失败登录尝试次数是否超限（不统计成功登录，避免校园网同出口 IP 误杀）。"""
    window_start = utcnow() - timedelta(seconds=settings.LOGIN_IP_WINDOW_SECONDS)
    cnt = db.scalar(
        select(func.count(AuthAttempt.id)).where(
            AuthAttempt.ip_address == ip_address,
            AuthAttempt.scope == scope,
            AuthAttempt.success.is_(False),
            AuthAttempt.created_at >= window_start,
        )
    ) or 0
    return cnt < settings.LOGIN_IP_MAX_ATTEMPTS


def record_auth_attempt(db: Session, ip_address: str, scope: str, identifier: str, success: bool) -> None:
    db.add(
        AuthAttempt(
            ip_address=ip_address or "unknown",
            scope=scope,
            identifier=identifier[:128],
            success=success,
        )
    )
    db.flush()
