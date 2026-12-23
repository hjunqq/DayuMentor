from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.entities import Activity, ActivityStatus, Admin, Student

bearer_scheme = HTTPBearer(auto_error=False)


def get_client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for", "")
    if xff:
        return xff.split(",")[0].strip()
    x_real = request.headers.get("x-real-ip", "")
    if x_real:
        return x_real.strip()
    return request.client.host if request.client else "unknown"


def get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "")


def _decode_token_from_creds(creds: HTTPAuthorizationCredentials | None) -> dict:
    if not creds or creds.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="请先登录")
    try:
        return decode_access_token(creds.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="登录已过期，请重新登录")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的身份凭证")


def get_current_admin(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Admin:
    payload = _decode_token_from_creds(creds)
    if payload.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="仅管理员可访问此接口")
    admin = db.get(Admin, int(payload["sub"]))
    if not admin or not admin.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="管理员账号不可用")
    return admin


def get_current_student(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Student:
    payload = _decode_token_from_creds(creds)
    if payload.get("role") != "student":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="仅学生账号可访问此接口")
    student = db.get(Student, int(payload["sub"]))
    if not student or not student.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="学生账号不可用")
    activity = db.get(Activity, student.activity_id)
    if not activity or activity.status in (ActivityStatus.DRAFT, ActivityStatus.ARCHIVED):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="当前场次未开放或已归档，请重新登录")
    if activity.is_demo and activity.status != ActivityStatus.ACTIVE:
        active_other = db.scalar(
            select(Activity.id).where(
                Activity.status == ActivityStatus.ACTIVE,
                Activity.id != activity.id,
            )
        )
        if active_other is not None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="预演测试已结束，请重新登录参与正式抽签")
    return student
