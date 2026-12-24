from decimal import Decimal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_admin, get_request_id
from app.core.config import settings
from app.core.database import get_db
from app.core.security import encrypt_access_code, generate_access_code, hash_access_code
from app.models.entities import (
    Activity,
    ActivityStatus,
    Admin,
    Direction,
    DrawRecord,
    Major,
    MajorDirection,
    Mentor,
    PreAssignment,
    Student,
    StudentDirectionTask,
    TaskOverrideType,
)
from app.schemas import (
    AdminMentorContactUpdateRequest,
    AssignExtraQuotaRequest,
    DirectionCreateRequest,
    DirectionUpdateRequest,
    GenerateCodesRequest,
    GenerateMentorCodesRequest,
    LockExtraQuotaRequest,
    MajorCreateRequest,
    MajorDirectionsConfigRequest,
    MajorUpdateRequest,
    MentorCreateRequest,
    MentorUpdateRequest,
    PreAssignmentCreateRequest,
    StudentCreateRequest,
    StudentUpdateRequest,
    TaskOverrideRequest,
)
from app.services.audit_service import log_audit
from app.services.draw_service import (
    BusinessError,
    assign_major_extra_quota,
    create_pre_assignment,
    delete_pre_assignment,
    ensure_student_default_tasks,
    invalidate_activity_pools,
    sync_major_tasks,
    sync_student_tasks_on_major_change,
)
from app.services.excel_service import (
    build_mentor_contacts_template_bytes,
    build_mentor_template_bytes,
    build_student_template_bytes,
    export_mentor_codes_excel,
    export_student_codes_excel,
    import_mentor_contacts_excel,
    import_raw_mentors_excel,
    import_students_excel,
    import_template_mentors_excel,
)

router = APIRouter(prefix="/api/v1/admin", tags=["admin-resources"])

LOCKED_STATUSES = (ActivityStatus.ACTIVE, ActivityStatus.PAUSED, ActivityStatus.ENDED, ActivityStatus.ARCHIVED)


def _check_unlocked(db: Session, activity_id: int) -> Activity:
    act = db.get(Activity, activity_id)
    if not act:
        raise HTTPException(status_code=404, detail="活动不存在")
    if act.status in LOCKED_STATUSES:
        raise HTTPException(status_code=400, detail="活动已正式发布锁定，禁止修改核心规则或名单")
    return act


# ================= 方向管理 =================

@router.get("/activities/{activity_id}/directions")
def list_directions(activity_id: int, _admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    dirs = db.scalars(
        select(Direction).where(Direction.activity_id == activity_id).order_by(Direction.sort_order, Direction.id)
    ).all()
    m_counts = dict(
        db.execute(
            select(Mentor.direction_id, func.count(Mentor.id))
            .where(Mentor.activity_id == activity_id, Mentor.is_participating.is_(True))
            .group_by(Mentor.direction_id)
        ).all()
    )
    return [
        {
            "id": d.id,
            "activity_id": d.activity_id,
            "code": d.code,
            "name": d.name,
            "sheet_aliases": d.sheet_aliases,
            "sort_order": d.sort_order,
            "is_enabled": d.is_enabled,
            "enforce_group_mutex": d.enforce_group_mutex,
            "mentor_count": m_counts.get(d.id, 0),
            "pool_generated": d.pool_generated,
        }
        for d in dirs
    ]


@router.post("/activities/{activity_id}/directions")
def create_direction(
    activity_id: int,
    body: DirectionCreateRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    _check_unlocked(db, activity_id)
    if db.scalar(select(Direction).where(Direction.activity_id == activity_id, Direction.code == body.code.strip())):
        raise HTTPException(status_code=400, detail="方向编码已存在")
    d = Direction(
        activity_id=activity_id,
        code=body.code.strip().upper(),
        name=body.name.strip(),
        sheet_aliases=body.sheet_aliases.strip(),
        sort_order=body.sort_order,
        is_enabled=body.is_enabled,
        enforce_group_mutex=body.enforce_group_mutex,
    )
    db.add(d)
    db.flush()
    log_audit(db, activity_id=activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="DIRECTION_CREATE", target_type="DIRECTION", target_id=d.id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"code": d.code, "name": d.name, "enforce_group_mutex": d.enforce_group_mutex})
    db.commit()
    return {"id": d.id, "code": d.code, "name": d.name, "sheet_aliases": d.sheet_aliases, "sort_order": d.sort_order, "is_enabled": d.is_enabled, "enforce_group_mutex": d.enforce_group_mutex}


@router.put("/directions/{direction_id}")
def update_direction(
    direction_id: int,
    body: DirectionUpdateRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    d = db.get(Direction, direction_id)
    if not d:
        raise HTTPException(status_code=404, detail="方向不存在")
    _check_unlocked(db, d.activity_id)
    for field in ("name", "sheet_aliases", "sort_order", "is_enabled", "enforce_group_mutex"):
        v = getattr(body, field)
        if v is not None:
            setattr(d, field, v)
    if body.enforce_group_mutex is not None or body.is_enabled is not None:
        invalidate_activity_pools(db, d.activity_id, [d.id])
    log_audit(db, activity_id=d.activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="DIRECTION_UPDATE", target_type="DIRECTION", target_id=d.id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail=body.model_dump(exclude_none=True))
    db.commit()
    return {"id": d.id, "name": d.name, "sheet_aliases": d.sheet_aliases, "sort_order": d.sort_order, "is_enabled": d.is_enabled, "enforce_group_mutex": d.enforce_group_mutex}


@router.delete("/directions/{direction_id}")
def delete_direction(
    direction_id: int,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    d = db.get(Direction, direction_id)
    if not d:
        raise HTTPException(status_code=404, detail="方向不存在")
    _check_unlocked(db, d.activity_id)
    if db.scalar(select(func.count(Mentor.id)).where(Mentor.direction_id == direction_id)):
        raise HTTPException(status_code=400, detail="该方向下仍有导师记录，请先清空后再删除")
    db.delete(d)
    log_audit(db, activity_id=d.activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="DIRECTION_DELETE", target_type="DIRECTION", target_id=direction_id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"name": d.name})
    db.commit()
    return {"message": "方向已删除"}


# ================= 专业管理 =================

@router.get("/activities/{activity_id}/majors")
def list_majors(activity_id: int, _admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    majors = db.scalars(
        select(Major).where(Major.activity_id == activity_id).order_by(Major.sort_order, Major.id)
    ).all()
    mds = db.scalars(select(MajorDirection).where(MajorDirection.activity_id == activity_id).order_by(MajorDirection.sort_order)).all()
    dirs = {d.id: d for d in db.scalars(select(Direction).where(Direction.activity_id == activity_id)).all()}
    s_counts = dict(
        db.execute(
            select(Student.major_id, func.count(Student.id))
            .where(Student.activity_id == activity_id, Student.is_active.is_(True))
            .group_by(Student.major_id)
        ).all()
    )

    result = []
    for m in majors:
        m_mds = [x for x in mds if x.major_id == m.id]
        # 查出该专业被设为多抽的学生
        extra_students = []
        extra_delta = max(1, m.extra_draw_per_student or 1)
        if m.extra_quota_direction_id and m.extra_quota_count > 0:
            base_cnt = next((x.default_draw_count for x in m_mds if x.direction_id == m.extra_quota_direction_id), 1)
            rows = db.execute(
                select(Student.id, Student.student_no, Student.name, StudentDirectionTask.override_type)
                .join(StudentDirectionTask, StudentDirectionTask.student_id == Student.id)
                .where(
                    Student.major_id == m.id,
                    StudentDirectionTask.direction_id == m.extra_quota_direction_id,
                    StudentDirectionTask.required_count == base_cnt + extra_delta,
                )
                .order_by(Student.student_no)
            ).all()
            extra_students = [
                {"student_id": r[0], "student_no": r[1], "name": r[2], "override_type": r[3].value}
                for r in rows
            ]
        result.append({
            "id": m.id,
            "code": m.code,
            "name": m.name,
            "full_name": m.full_name,
            "is_enabled": m.is_enabled,
            "sort_order": m.sort_order,
            "student_count": s_counts.get(m.id, 0),
            "extra_quota_count": m.extra_quota_count,
            "extra_draw_per_student": extra_delta,
            "extra_quota_direction_id": m.extra_quota_direction_id,
            "extra_quota_mode": m.extra_quota_mode.value,
            "extra_quota_locked": m.extra_quota_locked,
            "extra_students": extra_students,
            "directions": [
                {
                    "direction_id": x.direction_id,
                    "direction_name": dirs[x.direction_id].name if x.direction_id in dirs else "",
                    "default_draw_count": x.default_draw_count,
                    "sort_order": x.sort_order,
                }
                for x in m_mds
            ],
        })
    return result


@router.post("/activities/{activity_id}/majors")
def create_major(
    activity_id: int,
    body: MajorCreateRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    _check_unlocked(db, activity_id)
    if db.scalar(select(Major).where(Major.activity_id == activity_id, Major.code == body.code.strip())):
        raise HTTPException(status_code=400, detail="专业编码已存在")
    m = Major(
        activity_id=activity_id,
        code=body.code.strip().upper(),
        name=body.name.strip(),
        full_name=(body.full_name or body.name).strip(),
        sort_order=body.sort_order,
        is_enabled=body.is_enabled,
    )
    db.add(m)
    db.flush()
    log_audit(db, activity_id=activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="MAJOR_CREATE", target_type="MAJOR", target_id=m.id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"code": m.code, "name": m.name})
    db.commit()
    return {"id": m.id, "code": m.code, "name": m.name}


@router.put("/majors/{major_id}")
def update_major(
    major_id: int,
    body: MajorUpdateRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    m = db.get(Major, major_id)
    if not m:
        raise HTTPException(status_code=404, detail="专业不存在")
    _check_unlocked(db, m.activity_id)
    for field in ("name", "full_name", "sort_order", "is_enabled"):
        v = getattr(body, field)
        if v is not None:
            setattr(m, field, v)
    log_audit(db, activity_id=m.activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="MAJOR_UPDATE", target_type="MAJOR", target_id=m.id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail=body.model_dump(exclude_none=True))
    db.commit()
    return {"id": m.id, "name": m.name, "full_name": m.full_name}


@router.delete("/majors/{major_id}")
def delete_major(
    major_id: int,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    m = db.get(Major, major_id)
    if not m:
        raise HTTPException(status_code=404, detail="专业不存在")
    _check_unlocked(db, m.activity_id)
    if db.scalar(select(func.count(Student.id)).where(Student.major_id == major_id)):
        raise HTTPException(status_code=400, detail="该专业下仍有学生记录，无法删除")
    db.delete(m)
    log_audit(db, activity_id=m.activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="MAJOR_DELETE", target_type="MAJOR", target_id=major_id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"name": m.name})
    db.commit()
    return {"message": "专业已删除"}


@router.put("/majors/{major_id}/directions")
def config_major_directions(
    major_id: int,
    body: MajorDirectionsConfigRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    m = db.get(Major, major_id)
    if not m:
        raise HTTPException(status_code=404, detail="专业不存在")
    _check_unlocked(db, m.activity_id)
    old_dir_ids = list(
        db.scalars(select(MajorDirection.direction_id).where(MajorDirection.major_id == major_id)).all()
    )
    db.execute(delete(MajorDirection).where(MajorDirection.major_id == major_id))
    new_dir_ids: list[int] = []
    for i, item in enumerate(body.items):
        d = db.get(Direction, item.direction_id)
        if not d or d.activity_id != m.activity_id:
            raise HTTPException(status_code=400, detail=f"无效方向 ID: {item.direction_id}")
        db.add(
            MajorDirection(
                activity_id=m.activity_id,
                major_id=m.id,
                direction_id=d.id,
                default_draw_count=item.default_draw_count,
                sort_order=item.sort_order or i,
            )
        )
        new_dir_ids.append(d.id)
    invalidate_activity_pools(db, m.activity_id, set(old_dir_ids) | set(new_dir_ids))
    db.flush()
    sync_major_tasks(db, m)
    log_audit(db, activity_id=m.activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="MAJOR_DIRECTIONS_CONFIG", target_type="MAJOR", target_id=m.id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail=body.model_dump())
    db.commit()
    return {"message": "专业方向配置已更新"}


@router.post("/majors/{major_id}/assign-extra-quota")
def assign_extra_quota_api(
    major_id: int,
    body: AssignExtraQuotaRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    try:
        picked = assign_major_extra_quota(
            db,
            major_id=major_id,
            direction_id=body.direction_id,
            extra_count=body.extra_count,
            extra_draw_per_student=body.extra_draw_per_student,
            mode=body.mode,
            manual_student_ids=body.manual_student_ids,
            actor_id=admin.id,
            actor_name=admin.username,
            ip_address=get_client_ip(request),
        )
        db.commit()
        return {"message": "多抽学生名单已生成", "picked": picked}
    except BusinessError as exc:
        db.rollback()
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.post("/majors/{major_id}/lock-extra-quota")
def lock_extra_quota_api(
    major_id: int,
    body: LockExtraQuotaRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    m = db.get(Major, major_id)
    if not m:
        raise HTTPException(status_code=404, detail="专业不存在")
    _check_unlocked(db, m.activity_id)
    m.extra_quota_locked = body.locked
    log_audit(db, activity_id=m.activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="EXTRA_QUOTA_LOCK" if body.locked else "EXTRA_QUOTA_UNLOCK", target_type="MAJOR", target_id=m.id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"locked": body.locked})
    db.commit()
    return {"message": "已锁定多抽名单" if body.locked else "已解锁多抽名单", "locked": m.extra_quota_locked}


# ================= 学生管理 =================

@router.get("/templates/students")
def download_student_template(_admin: Admin = Depends(get_current_admin)):
    return Response(
        content=build_student_template_bytes(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote('学生名单导入模板.xlsx')}"},
    )


@router.get("/activities/{activity_id}/students")
def list_students(
    activity_id: int,
    major_id: int | None = Query(default=None),
    status_filter: str = Query(default=""),
    keyword: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    _admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    q = select(Student).where(Student.activity_id == activity_id)
    if major_id:
        q = q.where(Student.major_id == major_id)
    if keyword.strip():
        kw = f"%{keyword.strip()}%"
        q = q.where((Student.name.ilike(kw)) | (Student.student_no.ilike(kw)) | (Student.class_name.ilike(kw)))

    all_matching = db.scalars(q.order_by(Student.major_id, Student.student_no)).all()
    sids = [s.id for s in all_matching]
    tasks = db.scalars(select(StudentDirectionTask).where(StudentDirectionTask.student_id.in_(sids))).all() if sids else []
    tasks_by_s: dict[int, list[StudentDirectionTask]] = {}
    for t in tasks:
        tasks_by_s.setdefault(t.student_id, []).append(t)

    filtered = []
    for s in all_matching:
        st_tasks = tasks_by_s.get(s.id, [])
        req = sum(t.required_count for t in st_tasks)
        comp = sum(t.completed_count for t in st_tasks)
        st_status = "COMPLETED" if req > 0 and comp >= req else ("PARTIAL" if comp > 0 else "NOT_STARTED")
        if status_filter and st_status != status_filter:
            continue
        filtered.append((s, st_tasks, req, comp, st_status))

    total = len(filtered)
    sliced = filtered[(page - 1) * page_size : page * page_size]
    majors = {m.id: m for m in db.scalars(select(Major).where(Major.activity_id == activity_id)).all()}
    dirs = {d.id: d for d in db.scalars(select(Direction).where(Direction.activity_id == activity_id)).all()}

    items = [
        {
            "id": s.id,
            "student_no": s.student_no,
            "name": s.name,
            "class_name": s.class_name,
            "major_id": s.major_id,
            "major_name": majors[s.major_id].name if s.major_id in majors else "",
            "is_simulated": s.is_simulated,
            "is_active": s.is_active,
            "required_count": req,
            "completed_count": comp,
            "status": st_status,
            "has_code": bool(s.access_code_hash),
            "last_login_at": s.last_login_at.isoformat() if s.last_login_at else None,
            "tasks": [
                {
                    "direction_id": t.direction_id,
                    "direction_name": dirs[t.direction_id].name if t.direction_id in dirs else "",
                    "required_count": t.required_count,
                    "completed_count": t.completed_count,
                    "override_type": t.override_type.value,
                }
                for t in st_tasks
            ],
        }
        for s, st_tasks, req, comp, st_status in sliced
    ]
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.post("/activities/{activity_id}/students")
def create_student(
    activity_id: int,
    body: StudentCreateRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    _check_unlocked(db, activity_id)
    maj = db.get(Major, body.major_id)
    if not maj or maj.activity_id != activity_id:
        raise HTTPException(status_code=400, detail="专业不存在")
    if db.scalar(select(Student).where(Student.activity_id == activity_id, Student.student_no == body.student_no.strip())):
        raise HTTPException(status_code=400, detail="学号已存在")
    code = (body.access_code or generate_access_code(8)).strip().upper()
    st = Student(
        activity_id=activity_id,
        major_id=maj.id,
        student_no=body.student_no.strip(),
        name=body.name.strip(),
        class_name=body.class_name.strip(),
        access_code_hash=hash_access_code(code),
        access_code_cipher=encrypt_access_code(code),
        is_simulated=body.is_simulated,
    )
    db.add(st)
    db.flush()
    ensure_student_default_tasks(db, st)
    invalidate_activity_pools(db, activity_id)
    log_audit(db, activity_id=activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="STUDENT_CREATE", target_type="STUDENT", target_id=st.id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"student_no": st.student_no, "name": st.name})
    db.commit()
    return {"id": st.id, "student_no": st.student_no, "name": st.name, "access_code": code}


@router.put("/students/{student_id}")
def update_student(
    student_id: int,
    body: StudentUpdateRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    st = db.get(Student, student_id)
    if not st:
        raise HTTPException(status_code=404, detail="学生不存在")
    _check_unlocked(db, st.activity_id)
    if body.major_id is not None and body.major_id != st.major_id:
        try:
            sync_student_tasks_on_major_change(db, st, body.major_id)
        except BusinessError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message)
    for field in ("name", "class_name", "is_active"):
        v = getattr(body, field)
        if v is not None:
            setattr(st, field, v)
    ensure_student_default_tasks(db, st)
    invalidate_activity_pools(db, st.activity_id)
    log_audit(db, activity_id=st.activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="STUDENT_UPDATE", target_type="STUDENT", target_id=st.id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail=body.model_dump(exclude_none=True))
    db.commit()
    return {"id": st.id, "student_no": st.student_no, "name": st.name}


@router.delete("/students/{student_id}")
def delete_student(
    student_id: int,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    st = db.get(Student, student_id)
    if not st:
        raise HTTPException(status_code=404, detail="学生不存在")
    _check_unlocked(db, st.activity_id)
    if db.scalar(select(func.count(PreAssignment.id)).where(PreAssignment.student_id == student_id)):
        raise HTTPException(status_code=400, detail="该学生存在先行定向备案，请先前往「定向备案」撤销后再删除")
    if db.scalar(select(func.count(DrawRecord.id)).where(DrawRecord.student_id == student_id)):
        raise HTTPException(status_code=400, detail="该学生已有抽签记录，不可删除")
    invalidate_activity_pools(db, st.activity_id)
    db.delete(st)
    log_audit(db, activity_id=st.activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="STUDENT_DELETE", target_type="STUDENT", target_id=student_id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"student_no": st.student_no})
    db.commit()
    return {"message": "学生已删除"}


@router.put("/students/{student_id}/tasks/{direction_id}")
def override_student_task(
    student_id: int,
    direction_id: int,
    body: TaskOverrideRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    st = db.get(Student, student_id)
    if not st:
        raise HTTPException(status_code=404, detail="学生不存在")
    _check_unlocked(db, st.activity_id)
    task = db.scalar(
        select(StudentDirectionTask).where(
            StudentDirectionTask.student_id == student_id,
            StudentDirectionTask.direction_id == direction_id,
        )
    )
    if not task:
        task = StudentDirectionTask(
            activity_id=st.activity_id,
            student_id=student_id,
            direction_id=direction_id,
            required_count=body.required_count,
            override_type=TaskOverrideType.ADMIN_MANUAL,
            completed_count=0,
        )
        db.add(task)
    else:
        if body.required_count < task.completed_count:
            raise HTTPException(status_code=400, detail="应抽次数不能小于已完成次数")
        task.required_count = body.required_count
        task.override_type = TaskOverrideType.ADMIN_MANUAL
    invalidate_activity_pools(db, st.activity_id, [direction_id])
    log_audit(db, activity_id=st.activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="STUDENT_TASK_OVERRIDE", target_type="STUDENT", target_id=student_id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"direction_id": direction_id, "required_count": body.required_count})
    db.commit()
    return {"message": "抽签次数已更新"}


@router.post("/activities/{activity_id}/students/import")
async def import_students(
    activity_id: int,
    request: Request,
    file: UploadFile = File(...),
    is_simulated: bool = Query(default=False),
    dry_run: bool = Query(default=False),
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    _check_unlocked(db, activity_id)
    content = await file.read()
    try:
        res = import_students_excel(db, activity_id=activity_id, file_bytes=content, is_simulated=is_simulated)
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"导入失败：{exc}")
    if dry_run:
        db.rollback()
        return {"dry_run": True, **res}
    log_audit(db, activity_id=activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="STUDENTS_IMPORT", target_type="ACTIVITY", target_id=activity_id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"filename": file.filename, "is_simulated": is_simulated, "created": res.get("created"), "updated": res.get("updated"), "duplicate_in_file": res.get("duplicate_in_file"), "errors": res.get("errors", [])[:20]})
    db.commit()
    return {"dry_run": False, **res}


@router.post("/activities/{activity_id}/students/generate-codes")
def generate_student_codes(
    activity_id: int,
    body: GenerateCodesRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    q = select(Student).where(Student.activity_id == activity_id, Student.is_active.is_(True))
    if body.student_ids:
        q = q.where(Student.id.in_(body.student_ids))
    students = db.scalars(q).all()
    count = 0
    for s in students:
        if body.overwrite or not s.access_code_cipher:
            code = generate_access_code(8)
            s.access_code_hash = hash_access_code(code)
            s.access_code_cipher = encrypt_access_code(code)
            count += 1
    log_audit(db, activity_id=activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="STUDENT_CODES_GENERATE", target_type="ACTIVITY", target_id=activity_id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"generated_count": count, "overwrite": body.overwrite})
    db.commit()
    return {"message": f"已生成 {count} 个学生登录验证码", "generated_count": count}


@router.get("/activities/{activity_id}/students/export-codes")
def export_student_codes(
    activity_id: int,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    act = db.get(Activity, activity_id)
    if not act:
        raise HTTPException(status_code=404, detail="活动不存在")
    content = export_student_codes_excel(db, act)
    log_audit(db, activity_id=activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="STUDENT_CODES_EXPORT", target_type="ACTIVITY", target_id=activity_id, request_id=get_request_id(request), ip_address=get_client_ip(request))
    db.commit()
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote('学生登录凭证分发单.xlsx')}"},
    )


# ================= 导师管理 =================

@router.get("/templates/mentors")
def download_mentor_template(_admin: Admin = Depends(get_current_admin)):
    return Response(
        content=build_mentor_template_bytes(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote('导师名单导入模板.xlsx')}"},
    )


@router.get("/activities/{activity_id}/mentors")
def list_mentors(
    activity_id: int,
    direction_id: int | None = Query(default=None),
    draw_status: str = Query(default=""),
    keyword: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    _admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    q = select(Mentor).where(Mentor.activity_id == activity_id)
    if direction_id:
        q = q.where(Mentor.direction_id == direction_id)
    if keyword.strip():
        kw = f"%{keyword.strip()}%"
        q = q.where((Mentor.name.ilike(kw)) | (Mentor.mentor_code.ilike(kw)) | (Mentor.college.ilike(kw)) | (Mentor.title.ilike(kw)))
    dirs = {d.id: d for d in db.scalars(select(Direction).where(Direction.activity_id == activity_id)).all()}
    all_rows = db.scalars(q.order_by(Mentor.direction_id, Mentor.mentor_code)).all()

    filtered = []
    for m in all_rows:
        d = dirs.get(m.direction_id)
        target_cap = m.allocated_tickets if (d and d.pool_generated and m.allocated_tickets > 0) else m.max_students
        if m.drawn_count <= 0:
            st = "UNTOUCHED"
        elif target_cap > 0 and m.drawn_count >= target_cap:
            st = "FULL"
        else:
            st = "PARTIAL"
        if draw_status == "DRAWN" and m.drawn_count <= 0:
            continue
        elif draw_status in ("UNTOUCHED", "PARTIAL", "FULL") and st != draw_status:
            continue
        filtered.append((m, st, target_cap))

    total = len(filtered)
    sliced = filtered[(page - 1) * page_size : page * page_size]
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": m.id,
                "mentor_code": m.mentor_code,
                "name": m.name,
                "direction_id": m.direction_id,
                "direction_name": dirs[m.direction_id].name if m.direction_id in dirs else "",
                "college": m.college,
                "title": m.title,
                "sub_group": m.sub_group or "",
                "min_students": m.min_students,
                "max_students": m.max_students,
                "weight": float(m.weight),
                "is_participating": m.is_participating,
                "is_simulated": m.is_simulated,
                "allocated_tickets": m.allocated_tickets,
                "drawn_count": m.drawn_count,
                "remaining_tickets": max(0, target_cap - m.drawn_count),
                "draw_status": st,
                "email": m.email or "",
                "phone": m.phone or "",
                "office": m.office or "",
                "has_access_code": bool(m.access_code_hash),
            }
            for m, st, target_cap in sliced
        ],
    }


@router.post("/activities/{activity_id}/mentors")
def create_mentor(
    activity_id: int,
    body: MentorCreateRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    _check_unlocked(db, activity_id)
    if body.max_students < body.min_students:
        raise HTTPException(status_code=400, detail="最高指导人数不能小于最低指导人数")
    if db.scalar(select(Mentor).where(Mentor.activity_id == activity_id, Mentor.mentor_code == body.mentor_code.strip())):
        raise HTTPException(status_code=400, detail="导师唯一编号已存在")
    m = Mentor(
        activity_id=activity_id,
        direction_id=body.direction_id,
        mentor_code=body.mentor_code.strip(),
        name=body.name.strip(),
        college=body.college.strip(),
        title=body.title.strip(),
        sub_group=body.sub_group.strip(),
        min_students=body.min_students,
        max_students=body.max_students,
        weight=Decimal(str(body.weight)),
        email=(body.email or "").strip(),
        phone=(body.phone or "").strip(),
        office=(body.office or "").strip(),
        is_participating=body.is_participating,
        is_simulated=body.is_simulated,
    )
    if body.access_code and body.access_code.strip():
        ac = body.access_code.strip().upper()
        m.access_code_hash = hash_access_code(ac)
        m.access_code_cipher = encrypt_access_code(ac)
    db.add(m)
    invalidate_activity_pools(db, activity_id, [body.direction_id])
    db.flush()
    log_audit(db, activity_id=activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="MENTOR_CREATE", target_type="MENTOR", target_id=m.id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"mentor_code": m.mentor_code, "name": m.name})
    db.commit()
    return {"id": m.id, "mentor_code": m.mentor_code}


@router.put("/mentors/{mentor_id}")
def update_mentor(
    mentor_id: int,
    body: MentorUpdateRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    m = db.get(Mentor, mentor_id)
    if not m:
        raise HTTPException(status_code=404, detail="导师不存在")
    _check_unlocked(db, m.activity_id)
    mn = body.min_students if body.min_students is not None else m.min_students
    mx = body.max_students if body.max_students is not None else m.max_students
    if mx < mn:
        raise HTTPException(status_code=400, detail="最高指导人数不能小于最低指导人数")
    old_dir_id = m.direction_id
    for field in ("direction_id", "name", "college", "title", "sub_group", "min_students", "max_students", "is_participating"):
        v = getattr(body, field)
        if v is not None:
            setattr(m, field, v)
    if body.weight is not None:
        m.weight = Decimal(str(body.weight))
    invalidate_activity_pools(db, m.activity_id, [old_dir_id, m.direction_id])
    log_audit(db, activity_id=m.activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="MENTOR_UPDATE", target_type="MENTOR", target_id=m.id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail=body.model_dump(exclude_none=True))
    db.commit()
    return {"id": m.id, "mentor_code": m.mentor_code}


@router.delete("/mentors/{mentor_id}")
def delete_mentor(
    mentor_id: int,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    m = db.get(Mentor, mentor_id)
    if not m:
        raise HTTPException(status_code=404, detail="导师不存在")
    _check_unlocked(db, m.activity_id)
    if db.scalar(select(func.count(PreAssignment.id)).where(PreAssignment.mentor_id == mentor_id)):
        raise HTTPException(status_code=400, detail="该导师存在先行定向备案，请先前往「定向备案」撤销后再删除")
    if db.scalar(select(func.count(DrawRecord.id)).where(DrawRecord.mentor_id == mentor_id)):
        raise HTTPException(status_code=400, detail="该导师已有分配记录，不可删除")
    invalidate_activity_pools(db, m.activity_id, [m.direction_id])
    db.delete(m)
    log_audit(db, activity_id=m.activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="MENTOR_DELETE", target_type="MENTOR", target_id=mentor_id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"mentor_code": m.mentor_code})
    db.commit()
    return {"message": "导师已删除"}


@router.get("/mentors/{mentor_id}/students")
def get_mentor_students(mentor_id: int, _admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    m = db.get(Mentor, mentor_id)
    if not m:
        raise HTTPException(status_code=404, detail="导师不存在")
    recs = db.scalars(select(DrawRecord).where(DrawRecord.mentor_id == mentor_id).order_by(DrawRecord.created_at)).all()
    sids = [r.student_id for r in recs]
    students = {s.id: s for s in (db.scalars(select(Student).where(Student.id.in_(sids))).all() if sids else [])}
    majors = {mj.id: mj for mj in db.scalars(select(Major).where(Major.activity_id == m.activity_id)).all()}
    return {
        "mentor_code": m.mentor_code,
        "mentor_name": m.name,
        "mentor_email": m.email or "",
        "mentor_phone": m.phone or "",
        "mentor_office": m.office or "",
        "students": [
            {
                "student_no": students[r.student_id].student_no if r.student_id in students else "",
                "name": students[r.student_id].name if r.student_id in students else "",
                "class_name": (students[r.student_id].class_name or "") if r.student_id in students else "",
                "phone": (students[r.student_id].phone or "") if r.student_id in students else "",
                "email": (students[r.student_id].email or "") if r.student_id in students else "",
                "major_name": majors[r.major_id].name if r.major_id in majors else "",
                "source": r.source.value,
                "remark": r.remark or "",
                "drawn_at": r.created_at.isoformat(),
            }
            for r in recs
        ],
    }


@router.put("/mentors/{mentor_id}/contact")
def update_mentor_contact(
    mentor_id: int,
    body: AdminMentorContactUpdateRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """锁定/结束后安全更新导师邮箱、电话、办公地点与查询码（不影响签池与抽签结果）。"""
    m = db.get(Mentor, mentor_id)
    if not m:
        raise HTTPException(status_code=404, detail="导师不存在")
    if body.email is not None:
        em = body.email.strip()
        if em and "@" not in em:
            raise HTTPException(status_code=400, detail="电子邮箱格式不正确")
        m.email = em
    if body.phone is not None:
        m.phone = body.phone.strip()
    if body.office is not None:
        m.office = body.office.strip()
    code_updated = False
    if body.access_code is not None and body.access_code.strip():
        ac = body.access_code.strip().upper()
        if len(ac) < 4 or len(ac) > 32:
            raise HTTPException(status_code=400, detail="查询码长度需为 4～32 位")
        m.access_code_hash = hash_access_code(ac)
        m.access_code_cipher = encrypt_access_code(ac)
        code_updated = True
    log_audit(
        db,
        activity_id=m.activity_id,
        actor_type="ADMIN",
        actor_id=admin.id,
        actor_name=admin.username,
        action="ADMIN_MENTOR_CONTACT_UPDATE",
        target_type="MENTOR",
        target_id=m.id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
        detail={"mentor_code": m.mentor_code, "email": m.email, "phone_set": bool(m.phone), "office": m.office, "code_updated": code_updated},
    )
    db.commit()
    return {"id": m.id, "email": m.email, "phone": m.phone, "office": m.office, "has_access_code": bool(m.access_code_hash)}


@router.get("/templates/mentor-contacts")
def download_mentor_contacts_template(
    activity_id: int | None = Query(default=None),
    _admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    act = db.get(Activity, activity_id) if activity_id else None
    content = build_mentor_contacts_template_bytes(db if act else None, act)
    filename = "导师邮箱与联系方式维护表.xlsx" if act else "导师邮箱与联系方式导入模板.xlsx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )


@router.post("/activities/{activity_id}/mentors/import-contacts")
async def import_mentor_contacts(
    activity_id: int,
    request: Request,
    file: UploadFile = File(...),
    use_phone_last4: bool = Query(default=False),
    dry_run: bool = Query(default=False),
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """锁定/结束后仍可安全批量导入导师邮箱、电话、办公地点与可选查询码。"""
    if not db.get(Activity, activity_id):
        raise HTTPException(status_code=404, detail="活动不存在")
    content = await file.read()
    try:
        res = import_mentor_contacts_excel(
            db,
            activity_id=activity_id,
            file_bytes=content,
            use_phone_last4=use_phone_last4,
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"导入失败：{exc}")
    if dry_run:
        db.rollback()
        return {"dry_run": True, **res}
    log_audit(
        db,
        activity_id=activity_id,
        actor_type="ADMIN",
        actor_id=admin.id,
        actor_name=admin.username,
        action="MENTOR_CONTACTS_IMPORT",
        target_type="ACTIVITY",
        target_id=activity_id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
        detail={"filename": file.filename, "updated": res.get("updated"), "skipped": res.get("skipped"), "errors": res.get("errors", [])[:20]},
    )
    db.commit()
    return {"dry_run": False, **res}


@router.post("/activities/{activity_id}/mentors/generate-codes")
def generate_mentor_codes(
    activity_id: int,
    body: GenerateMentorCodesRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """批量生成 6 位导师专属查询码（默认不覆盖已有查询码，不影响签池与结果）。"""
    if not db.get(Activity, activity_id):
        raise HTTPException(status_code=404, detail="活动不存在")
    q = select(Mentor).where(Mentor.activity_id == activity_id, Mentor.is_participating.is_(True))
    if body.mentor_ids:
        q = q.where(Mentor.id.in_(body.mentor_ids))
    mentors = db.scalars(q).all()
    count = 0
    for m in mentors:
        if body.overwrite or not m.access_code_cipher:
            code = generate_access_code(6)
            m.access_code_hash = hash_access_code(code)
            m.access_code_cipher = encrypt_access_code(code)
            count += 1
    log_audit(
        db,
        activity_id=activity_id,
        actor_type="ADMIN",
        actor_id=admin.id,
        actor_name=admin.username,
        action="MENTOR_CODES_GENERATE",
        target_type="ACTIVITY",
        target_id=activity_id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
        detail={"generated_count": count, "overwrite": body.overwrite},
    )
    db.commit()
    return {"message": f"已生成 {count} 位导师专属查询码", "generated_count": count}


@router.get("/activities/{activity_id}/mentors/export-codes")
def export_mentor_codes(
    activity_id: int,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    act = db.get(Activity, activity_id)
    if not act:
        raise HTTPException(status_code=404, detail="活动不存在")
    login_url = f"{settings.PUBLIC_BASE_URL.rstrip('/')}/mentor/login"
    content = export_mentor_codes_excel(db, act, login_url=login_url)
    log_audit(
        db,
        activity_id=activity_id,
        actor_type="ADMIN",
        actor_id=admin.id,
        actor_name=admin.username,
        action="MENTOR_CODES_EXPORT",
        target_type="ACTIVITY",
        target_id=activity_id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
    )
    db.commit()
    filename = quote(f"导师查询码与联系方式分发单_{act.public_slug}.xlsx")
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )


@router.post("/activities/{activity_id}/mentors/import-raw")
async def import_mentors_raw(
    activity_id: int,
    request: Request,
    file: UploadFile = File(...),
    is_simulated: bool = Query(default=False),
    anonymize_names: bool = Query(default=False),
    dry_run: bool = Query(default=False),
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    _check_unlocked(db, activity_id)
    content = await file.read()
    try:
        res = import_raw_mentors_excel(
            db,
            activity_id=activity_id,
            file_bytes=content,
            is_simulated=is_simulated or anonymize_names,
            anonymize_names=anonymize_names,
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"原始 Excel 导入失败：{exc}")
    if dry_run:
        db.rollback()
        return {"dry_run": True, **res}
    log_audit(db, activity_id=activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="MENTORS_IMPORT_RAW", target_type="ACTIVITY", target_id=activity_id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"filename": file.filename, "anonymize_names": anonymize_names, "created": res.get("created"), "updated": res.get("updated"), "directions": res.get("directions"), "duplicate_in_file": res.get("duplicate_in_file"), "errors": res.get("errors", [])[:20]})
    db.commit()
    return {"dry_run": False, **res}


@router.post("/activities/{activity_id}/mentors/import-template")
async def import_mentors_tpl(
    activity_id: int,
    request: Request,
    file: UploadFile = File(...),
    is_simulated: bool = Query(default=False),
    anonymize_names: bool = Query(default=False),
    dry_run: bool = Query(default=False),
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    _check_unlocked(db, activity_id)
    content = await file.read()
    try:
        res = import_template_mentors_excel(
            db,
            activity_id=activity_id,
            file_bytes=content,
            is_simulated=is_simulated or anonymize_names,
            anonymize_names=anonymize_names,
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"模板导入失败：{exc}")
    if dry_run:
        db.rollback()
        return {"dry_run": True, **res}
    log_audit(db, activity_id=activity_id, actor_type="ADMIN", actor_id=admin.id, actor_name=admin.username, action="MENTORS_IMPORT_TEMPLATE", target_type="ACTIVITY", target_id=activity_id, request_id=get_request_id(request), ip_address=get_client_ip(request), detail={"filename": file.filename, "anonymize_names": anonymize_names, "created": res.get("created"), "updated": res.get("updated"), "directions": res.get("directions"), "duplicate_in_file": res.get("duplicate_in_file"), "errors": res.get("errors", [])[:20]})
    db.commit()
    return {"dry_run": False, **res}


# ================= 先行定向备案管理 =================

@router.get("/activities/{activity_id}/pre-assignments")
def list_pre_assignments(
    activity_id: int,
    direction_id: int | None = Query(default=None),
    _admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    act = db.get(Activity, activity_id)
    if not act:
        raise HTTPException(status_code=404, detail="活动不存在")
    q = select(PreAssignment).where(PreAssignment.activity_id == activity_id)
    if direction_id:
        q = q.where(PreAssignment.direction_id == direction_id)
    rows = db.scalars(q.order_by(PreAssignment.id.desc())).all()
    dirs = {d.id: d for d in db.scalars(select(Direction).where(Direction.activity_id == activity_id)).all()}
    majors = {m.id: m for m in db.scalars(select(Major).where(Major.activity_id == activity_id)).all()}
    sids = {r.student_id for r in rows}
    mids = {r.mentor_id for r in rows}
    students = {s.id: s for s in (db.scalars(select(Student).where(Student.id.in_(sids))).all() if sids else [])}
    mentors = {m.id: m for m in (db.scalars(select(Mentor).where(Mentor.id.in_(mids))).all() if mids else [])}
    return {
        "is_locked": act.status in LOCKED_STATUSES,
        "activity_status": act.status.value,
        "items": [
            {
                "id": r.id,
                "activity_id": r.activity_id,
                "direction_id": r.direction_id,
                "direction_name": dirs[r.direction_id].name if r.direction_id in dirs else "",
                "student_id": r.student_id,
                "student_no": students[r.student_id].student_no if r.student_id in students else "",
                "student_name": students[r.student_id].name if r.student_id in students else "",
                "major_name": majors[students[r.student_id].major_id].name if r.student_id in students and students[r.student_id].major_id in majors else "",
                "mentor_id": r.mentor_id,
                "mentor_code": mentors[r.mentor_id].mentor_code if r.mentor_id in mentors else "",
                "mentor_name": mentors[r.mentor_id].name if r.mentor_id in mentors else "",
                "mentor_title": mentors[r.mentor_id].title if r.mentor_id in mentors else "",
                "mentor_sub_group": (mentors[r.mentor_id].sub_group or "") if r.mentor_id in mentors else "",
                "mentor_college": mentors[r.mentor_id].college if r.mentor_id in mentors else "",
                "remark": r.remark,
                "created_by_name": r.created_by_name,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
    }


@router.post("/activities/{activity_id}/pre-assignments")
def create_pre_assignment_api(
    activity_id: int,
    body: PreAssignmentCreateRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    try:
        res = create_pre_assignment(
            db,
            activity_id=activity_id,
            student_id=body.student_id,
            mentor_id=body.mentor_id,
            remark=body.remark,
            actor_id=admin.id,
            actor_name=admin.username,
            request_id=get_request_id(request),
            ip_address=get_client_ip(request),
        )
        db.commit()
        return res
    except BusinessError as exc:
        db.rollback()
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.delete("/pre-assignments/{pre_assignment_id}")
def delete_pre_assignment_api(
    pre_assignment_id: int,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    try:
        res = delete_pre_assignment(
            db,
            pre_assignment_id=pre_assignment_id,
            actor_id=admin.id,
            actor_name=admin.username,
            request_id=get_request_id(request),
            ip_address=get_client_ip(request),
        )
        db.commit()
        return res
    except BusinessError as exc:
        db.rollback()
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
