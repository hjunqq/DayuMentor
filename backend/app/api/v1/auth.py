from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import (
    _decode_token_from_creds,
    assert_student_activity_valid,
    bearer_scheme,
    get_client_ip,
    get_current_admin,
    get_request_id,
)
from app.api.v1.public import _resolve_public_activity
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import check_ip_rate_limit, record_auth_attempt
from app.core.security import (
    create_access_token,
    decode_access_token,
    ensure_utc,
    hash_password,
    utcnow,
    verify_access_code,
    verify_password,
)
from app.models.entities import Activity, ActivityStatus, Admin, Major, Student
from app.schemas import AdminLoginRequest, ChangePasswordRequest, StudentLoginRequest
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/admin/login")
def admin_login(body: AdminLoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = get_client_ip(request)
    req_id = get_request_id(request)
    if not check_ip_rate_limit(db, ip, "admin"):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="登录请求过于频繁，请稍后再试")

    admin = db.scalar(select(Admin).where(Admin.username == body.username.strip()))
    now = utcnow()
    if admin and admin.locked_until and ensure_utc(admin.locked_until) > now:
        record_auth_attempt(db, ip, "admin", body.username, False)
        db.commit()
        raise HTTPException(status_code=423, detail="账号因连续失败已临时锁定，请稍后再试")

    if not admin or not admin.is_active or not verify_password(body.password, admin.password_hash):
        record_auth_attempt(db, ip, "admin", body.username, False)
        if admin:
            admin.failed_login_count += 1
            if admin.failed_login_count >= settings.LOGIN_MAX_ATTEMPTS_PER_ACCOUNT:
                admin.locked_until = now + timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
                admin.failed_login_count = 0
        log_audit(
            db,
            activity_id=None,
            actor_type="SYSTEM",
            actor_id=admin.id if admin else None,
            actor_name=body.username,
            action="ADMIN_LOGIN_FAILED",
            target_type="ADMIN",
            target_id=body.username,
            request_id=req_id,
            ip_address=ip,
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")

    admin.failed_login_count = 0
    admin.locked_until = None
    admin.last_login_at = now
    record_auth_attempt(db, ip, "admin", admin.username, True)
    log_audit(
        db,
        activity_id=None,
        actor_type="ADMIN",
        actor_id=admin.id,
        actor_name=admin.username,
        action="ADMIN_LOGIN",
        target_type="ADMIN",
        target_id=admin.id,
        request_id=req_id,
        ip_address=ip,
    )
    db.commit()

    token = create_access_token(
        subject=str(admin.id),
        role="admin",
        extra={"username": admin.username, "display_name": admin.display_name},
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": "admin",
        "user": {
            "id": admin.id,
            "username": admin.username,
            "display_name": admin.display_name,
            "role": admin.role,
        },
    }


@router.post("/admin/change-password")
def admin_change_password(
    body: ChangePasswordRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if not verify_password(body.old_password, admin.password_hash):
        raise HTTPException(status_code=400, detail="原密码不正确")
    admin.password_hash = hash_password(body.new_password)
    log_audit(
        db,
        activity_id=None,
        actor_type="ADMIN",
        actor_id=admin.id,
        actor_name=admin.username,
        action="ADMIN_CHANGE_PASSWORD",
        target_type="ADMIN",
        target_id=admin.id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "密码修改成功"}


@router.post("/student/login")
def student_login(body: StudentLoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = get_client_ip(request)
    req_id = get_request_id(request)
    if not check_ip_rate_limit(db, ip, "student"):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="登录请求过于频繁，请 1 分钟后再试")

    try:
        activity = _resolve_public_activity(db, body.activity_slug)
    except HTTPException:
        raise HTTPException(status_code=404, detail="当前没有可登录的抽签活动")

    sno = body.student_no.strip()
    student = db.scalar(
        select(Student).where(Student.activity_id == activity.id, Student.student_no == sno)
    )
    now = utcnow()
    if student and student.locked_until and ensure_utc(student.locked_until) > now:
        record_auth_attempt(db, ip, "student", sno, False)
        db.commit()
        raise HTTPException(status_code=423, detail="错误次数过多，账号已临时锁定 15 分钟")

    if not student or not student.is_active or not verify_access_code(body.access_code, student.access_code_hash):
        record_auth_attempt(db, ip, "student", sno, False)
        if student:
            student.failed_login_count += 1
            if student.failed_login_count >= settings.LOGIN_MAX_ATTEMPTS_PER_ACCOUNT:
                student.locked_until = now + timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
                student.failed_login_count = 0
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="学号或手机号后四位不正确")

    student.failed_login_count = 0
    student.locked_until = None
    student.last_login_at = now
    record_auth_attempt(db, ip, "student", sno, True)
    log_audit(
        db,
        activity_id=activity.id,
        actor_type="STUDENT",
        actor_id=student.id,
        actor_name=f"{student.name}({student.student_no})",
        action="STUDENT_LOGIN",
        target_type="STUDENT",
        target_id=student.id,
        request_id=req_id,
        ip_address=ip,
    )
    db.commit()

    major = db.get(Major, student.major_id)
    token = create_access_token(
        subject=str(student.id),
        role="student",
        extra={"activity_id": activity.id, "student_no": student.student_no},
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": "student",
        "user": {
            "id": student.id,
            "student_no": student.student_no,
            "name": student.name,
            "class_name": student.class_name,
            "major_id": student.major_id,
            "major_name": major.name if major else "",
            "major_full_name": (major.full_name or major.name) if major else "",
            "is_simulated": student.is_simulated,
            "activity_id": activity.id,
            "activity_name": activity.name,
        },
    }


@router.get("/me")
def get_me(creds=Depends(bearer_scheme), db: Session = Depends(get_db)):
    payload = _decode_token_from_creds(creds)
    role = payload.get("role")
    if role == "admin":
        admin = db.get(Admin, int(payload["sub"]))
        if not admin or not admin.is_active:
            raise HTTPException(status_code=401, detail="账号不存在或已停用")
        return {"role": "admin", "user": {"id": admin.id, "username": admin.username, "display_name": admin.display_name}}
    if role == "student":
        st = db.get(Student, int(payload["sub"]))
        if not st or not st.is_active:
            raise HTTPException(status_code=401, detail="账号不存在或已停用")
        assert_student_activity_valid(db, st)
        maj = db.get(Major, st.major_id)
        return {
            "role": "student",
            "user": {
                "id": st.id,
                "student_no": st.student_no,
                "name": st.name,
                "major_name": maj.name if maj else "",
                "is_simulated": st.is_simulated,
                "activity_id": st.activity_id,
            },
        }
    raise HTTPException(status_code=401, detail="无效身份")
