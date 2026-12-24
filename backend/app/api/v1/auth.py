from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import (
    _decode_token_from_creds,
    assert_mentor_activity_valid,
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
from app.models.entities import Activity, ActivityStatus, Admin, Direction, Major, Mentor, Student
from app.schemas import AdminLoginRequest, ChangePasswordRequest, MentorLoginRequest, StudentLoginRequest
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


@router.post("/mentor/login")
def mentor_login(body: MentorLoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = get_client_ip(request)
    req_id = get_request_id(request)
    if not check_ip_rate_limit(db, ip, "mentor"):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="登录请求过于频繁，请 1 分钟后再试")

    try:
        activity = _resolve_public_activity(db, body.activity_slug)
    except HTTPException:
        raise HTTPException(status_code=404, detail="当前没有可登录的抽签活动")

    ident = body.identifier.strip()
    q = select(Mentor).where(
        Mentor.activity_id == activity.id,
        Mentor.is_participating.is_(True),
        (func.lower(Mentor.mentor_code) == ident.lower()) | (Mentor.name == ident),
    )
    if body.college and body.college.strip():
        q = q.where(Mentor.college == body.college.strip())
    candidates = db.scalars(q.order_by(Mentor.id)).all()
    now = utcnow()

    if not candidates:
        record_auth_attempt(db, ip, "mentor", ident, False)
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未找到匹配的指导教师或查询码不正确")

    if all(not m.access_code_hash for m in candidates):
        record_auth_attempt(db, ip, "mentor", ident, False)
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="管理员尚未分发导师查询码，请联系学院教务")

    unlocked = [m for m in candidates if not (m.locked_until and ensure_utc(m.locked_until) > now)]
    if not unlocked:
        record_auth_attempt(db, ip, "mentor", ident, False)
        db.commit()
        raise HTTPException(status_code=423, detail="错误次数过多，账号已临时锁定 15 分钟")

    matched = [
        m for m in unlocked
        if m.access_code_hash and verify_access_code(body.access_code, m.access_code_hash)
    ]
    if not matched:
        record_auth_attempt(db, ip, "mentor", ident, False)
        for m in unlocked:
            m.failed_login_count += 1
            if m.failed_login_count >= settings.LOGIN_MAX_ATTEMPTS_PER_ACCOUNT:
                m.locked_until = now + timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
                m.failed_login_count = 0
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="导师姓名/编号或专属查询码不正确")

    if len(matched) > 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": "检测到跨学院同名导师，请选择所属学院或输入导师编号登录",
                "colleges": [m.college for m in matched],
            },
        )

    mentor = matched[0]
    mentor.failed_login_count = 0
    mentor.locked_until = None
    mentor.last_login_at = now
    record_auth_attempt(db, ip, "mentor", mentor.mentor_code, True)
    log_audit(
        db,
        activity_id=activity.id,
        actor_type="MENTOR",
        actor_id=mentor.id,
        actor_name=f"{mentor.name}({mentor.mentor_code})",
        action="MENTOR_LOGIN",
        target_type="MENTOR",
        target_id=mentor.id,
        request_id=req_id,
        ip_address=ip,
    )
    db.commit()

    direction = db.get(Direction, mentor.direction_id)
    token = create_access_token(
        subject=str(mentor.id),
        role="mentor",
        extra={"activity_id": activity.id, "mentor_code": mentor.mentor_code},
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": "mentor",
        "user": {
            "id": mentor.id,
            "mentor_code": mentor.mentor_code,
            "name": mentor.name,
            "college": mentor.college,
            "title": mentor.title,
            "direction_name": direction.name if direction else "",
            "sub_group": mentor.sub_group or "",
            "email": mentor.email or "",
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
    if role == "mentor":
        mt = db.get(Mentor, int(payload["sub"]))
        if not mt or not mt.is_participating:
            raise HTTPException(status_code=401, detail="账号不存在或已停用")
        assert_mentor_activity_valid(db, mt)
        d = db.get(Direction, mt.direction_id)
        return {
            "role": "mentor",
            "user": {
                "id": mt.id,
                "mentor_code": mt.mentor_code,
                "name": mt.name,
                "college": mt.college,
                "direction_name": d.name if d else "",
                "email": mt.email or "",
                "activity_id": mt.activity_id,
            },
        }
    raise HTTPException(status_code=401, detail="无效身份")
