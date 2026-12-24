from decimal import Decimal
import json
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_admin, get_request_id
from app.core.config import settings
from app.core.database import get_db
from app.core.security import utcnow
from app.models.entities import (
    Activity,
    ActivityStatus,
    Admin,
    AuditLog,
    Direction,
    DrawRecord,
    Major,
    MajorDirection,
    Mentor,
    PoolTicket,
    SimulationRun,
    Student,
    StudentDirectionTask,
)
from app.schemas import (
    ActivityCreateRequest,
    ActivityUpdateRequest,
    GeneratePoolsRequest,
    SimulationRunRequest,
)
from app.services.audit_service import log_audit
from app.services.draw_service import (
    BusinessError,
    generate_pools_for_activity,
    get_makeup_draw_preview,
    perform_admin_makeup_draw,
)
from app.services.excel_service import export_report_excel
from app.services.lottery_engine import MentorQuotaSpec, validate_direction_feasibility
from app.services.precheck_service import run_activity_precheck
from app.services.qrcode_service import generate_qr_png_base64
from app.services.simulation_service import run_simulation

router = APIRouter(prefix="/api/v1/admin", tags=["admin-activities"])


def _ser_activity(a: Activity) -> dict:
    return {
        "id": a.id,
        "name": a.name,
        "academic_year": a.academic_year,
        "description": a.description,
        "rules_text": a.rules_text,
        "status": a.status.value,
        "public_slug": a.public_slug,
        "is_demo": a.is_demo,
        "start_at": a.start_at.isoformat() if a.start_at else None,
        "end_at": a.end_at.isoformat() if a.end_at else None,
        "published_at": a.published_at.isoformat() if a.published_at else None,
        "locked_at": a.locked_at.isoformat() if a.locked_at else None,
        "pool_commitment_hash": a.pool_commitment_hash or "",
        "created_at": a.created_at.isoformat(),
        "updated_at": a.updated_at.isoformat(),
    }


def _get_activity_or_404(db: Session, activity_id: int) -> Activity:
    act = db.get(Activity, activity_id)
    if not act:
        raise HTTPException(status_code=404, detail="活动不存在")
    return act


@router.get("/activities")
def list_activities(_admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    acts = db.scalars(select(Activity).order_by(Activity.id.desc())).all()
    return [_ser_activity(a) for a in acts]


@router.post("/activities")
def create_activity(
    body: ActivityCreateRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    exists = db.scalar(select(Activity).where(Activity.public_slug == body.public_slug))
    if exists:
        raise HTTPException(status_code=400, detail="活动访问标识 slug 已存在")
    act = Activity(
        name=body.name.strip(),
        academic_year=body.academic_year.strip(),
        description=body.description.strip(),
        rules_text=body.rules_text.strip(),
        public_slug=body.public_slug.strip(),
        is_demo=body.is_demo,
        start_at=body.start_at,
        end_at=body.end_at,
        status=ActivityStatus.DRAFT,
    )
    db.add(act)
    db.flush()
    log_audit(
        db,
        activity_id=act.id,
        actor_type="ADMIN",
        actor_id=admin.id,
        actor_name=admin.username,
        action="ACTIVITY_CREATE",
        target_type="ACTIVITY",
        target_id=act.id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
        detail={"name": act.name, "slug": act.public_slug, "is_demo": act.is_demo},
    )
    db.commit()
    return _ser_activity(act)


@router.get("/activities/{activity_id}")
def get_activity(activity_id: int, _admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    return _ser_activity(_get_activity_or_404(db, activity_id))


@router.put("/activities/{activity_id}")
def update_activity(
    activity_id: int,
    body: ActivityUpdateRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    act = _get_activity_or_404(db, activity_id)
    if act.status == ActivityStatus.ARCHIVED:
        raise HTTPException(status_code=400, detail="已归档活动不可编辑")
    changes = {}
    for field in ("name", "academic_year", "description", "rules_text", "start_at", "end_at"):
        val = getattr(body, field)
        if val is not None or field in body.model_fields_set:
            setattr(act, field, val)
            changes[field] = str(val) if val is not None else None
    log_audit(
        db,
        activity_id=act.id,
        actor_type="ADMIN",
        actor_id=admin.id,
        actor_name=admin.username,
        action="ACTIVITY_UPDATE",
        target_type="ACTIVITY",
        target_id=act.id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
        detail=changes,
    )
    db.commit()
    return _ser_activity(act)


@router.get("/activities/{activity_id}/live-mentors")
def get_live_mentors(
    activity_id: int,
    _admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """管理员端导师实时动态看板接口：动态展示每位导师已被抽到 / 未被抽到 / 已抽满及最新中签流。"""
    act = _get_activity_or_404(db, activity_id)
    directions = db.scalars(
        select(Direction)
        .where(Direction.activity_id == activity_id, Direction.is_enabled.is_(True))
        .order_by(Direction.sort_order, Direction.id)
    ).all()
    majors = {m.id: m for m in db.scalars(select(Major).where(Major.activity_id == activity_id)).all()}
    mentors = db.scalars(
        select(Mentor)
        .where(Mentor.activity_id == activity_id, Mentor.is_participating.is_(True))
        .order_by(Mentor.direction_id, Mentor.mentor_code)
    ).all()
    students = {
        s.id: s
        for s in db.scalars(select(Student).where(Student.activity_id == activity_id)).all()
    }
    records = db.scalars(
        select(DrawRecord)
        .where(DrawRecord.activity_id == activity_id)
        .order_by(DrawRecord.id.desc())
    ).all()

    dir_map = {d.id: d for d in directions}
    mentor_map = {m.id: m for m in mentors}

    recs_by_mentor: dict[int, list[dict]] = {}
    last_drawn_by_mentor: dict[int, str] = {}
    recent_draws: list[dict] = []

    for r in records:
        st = students.get(r.student_id)
        mt = mentor_map.get(r.mentor_id)
        d = dir_map.get(r.direction_id)
        mj = majors.get(r.major_id)
        ts = r.created_at.isoformat()
        if r.mentor_id not in last_drawn_by_mentor:
            last_drawn_by_mentor[r.mentor_id] = ts
        recs_by_mentor.setdefault(r.mentor_id, []).append({
            "student_no": st.student_no if st else "",
            "student_name": st.name if st else "",
            "major_name": mj.name if mj else "",
            "draw_seq": r.draw_seq,
            "source": r.source.value,
            "remark": r.remark or "",
            "drawn_at": ts,
        })
        if len(recent_draws) < 25 and mt and d:
            recent_draws.append({
                "record_id": r.id,
                "student_no": st.student_no if st else "",
                "student_name": st.name if st else "",
                "major_name": mj.name if mj else "",
                "direction_id": d.id,
                "direction_name": d.name,
                "mentor_id": mt.id,
                "mentor_name": mt.name,
                "mentor_title": mt.title,
                "mentor_sub_group": mt.sub_group or "",
                "mentor_college": mt.college,
                "source": r.source.value,
                "remark": r.remark or "",
                "drawn_at": ts,
            })

    mentor_items: list[dict] = []
    dir_stats: dict[int, dict] = {
        d.id: {
            "direction_id": d.id,
            "direction_name": d.name,
            "code": d.code,
            "total_mentors": 0,
            "drawn_mentors": 0,
            "untouched_mentors": 0,
            "partial_mentors": 0,
            "full_mentors": 0,
            "total_tickets": 0,
            "drawn_tickets": 0,
        }
        for d in directions
    }

    drawn_mentors = untouched_mentors = partial_mentors = full_mentors = 0
    total_tickets = drawn_tickets = 0

    for m in mentors:
        d = dir_map.get(m.direction_id)
        if not d:
            continue
        m_recs = recs_by_mentor.get(m.id, [])
        drawn_cnt = len(m_recs)
        target_cap = m.allocated_tickets if (d.pool_generated and m.allocated_tickets > 0) else m.max_students
        rem_cnt = max(0, target_cap - drawn_cnt)

        if drawn_cnt == 0:
            draw_status = "UNTOUCHED"
            untouched_mentors += 1
            dir_stats[d.id]["untouched_mentors"] += 1
        elif target_cap > 0 and drawn_cnt >= target_cap:
            draw_status = "FULL"
            drawn_mentors += 1
            full_mentors += 1
            dir_stats[d.id]["drawn_mentors"] += 1
            dir_stats[d.id]["full_mentors"] += 1
        else:
            draw_status = "PARTIAL"
            drawn_mentors += 1
            partial_mentors += 1
            dir_stats[d.id]["drawn_mentors"] += 1
            dir_stats[d.id]["partial_mentors"] += 1

        dir_stats[d.id]["total_mentors"] += 1
        dir_stats[d.id]["total_tickets"] += target_cap
        dir_stats[d.id]["drawn_tickets"] += drawn_cnt
        total_tickets += target_cap
        drawn_tickets += drawn_cnt

        mentor_items.append({
            "id": m.id,
            "mentor_code": m.mentor_code,
            "name": m.name,
            "college": m.college,
            "title": m.title,
            "sub_group": m.sub_group or "",
            "direction_id": d.id,
            "direction_name": d.name,
            "min_students": m.min_students,
            "max_students": m.max_students,
            "allocated_tickets": target_cap,
            "drawn_count": drawn_cnt,
            "remaining_tickets": rem_cnt,
            "draw_status": draw_status,
            "is_simulated": m.is_simulated,
            "last_drawn_at": last_drawn_by_mentor.get(m.id),
            "students": m_recs,
        })

    # 按方向 sort_order 再按导师编号排列
    dir_order = {d.id: (d.sort_order, d.id) for d in directions}
    mentor_items.sort(key=lambda x: (dir_order.get(x["direction_id"], (999, 999)), x["mentor_code"]))

    return {
        "activity": _ser_activity(act),
        "summary": {
            "total_mentors": len(mentor_items),
            "drawn_mentors": drawn_mentors,
            "untouched_mentors": untouched_mentors,
            "partial_mentors": partial_mentors,
            "full_mentors": full_mentors,
            "total_tickets": total_tickets,
            "drawn_tickets": drawn_tickets,
            "remaining_tickets": max(0, total_tickets - drawn_tickets),
            "server_time": utcnow().isoformat(),
        },
        "directions": list(dir_stats.values()),
        "mentors": mentor_items,
        "recent_draws": recent_draws,
    }


@router.get("/activities/{activity_id}/dashboard")
def get_dashboard(activity_id: int, _admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    act = _get_activity_or_404(db, activity_id)
    majors = db.scalars(select(Major).where(Major.activity_id == activity_id).order_by(Major.sort_order, Major.id)).all()
    directions = db.scalars(select(Direction).where(Direction.activity_id == activity_id).order_by(Direction.sort_order, Direction.id)).all()
    students = db.scalars(select(Student).where(Student.activity_id == activity_id, Student.is_active.is_(True))).all()
    mentors = db.scalars(select(Mentor).where(Mentor.activity_id == activity_id, Mentor.is_participating.is_(True))).all()
    tasks = db.scalars(select(StudentDirectionTask).where(StudentDirectionTask.activity_id == activity_id)).all()

    tasks_by_student: dict[int, list[StudentDirectionTask]] = {}
    tasks_by_dir: dict[int, list[StudentDirectionTask]] = {}
    for t in tasks:
        tasks_by_student.setdefault(t.student_id, []).append(t)
        tasks_by_dir.setdefault(t.direction_id, []).append(t)

    total_required = 0
    total_drawn = 0
    completed_students = partial_students = not_started_students = 0
    for s in students:
        st_tasks = tasks_by_student.get(s.id, [])
        req = sum(t.required_count for t in st_tasks)
        comp = sum(t.completed_count for t in st_tasks)
        total_required += req
        total_drawn += comp
        if req > 0 and comp >= req:
            completed_students += 1
        elif comp > 0:
            partial_students += 1
        else:
            not_started_students += 1

    active_student_ids = {s.id for s in students}
    major_progress = []
    for m in majors:
        m_students = [s for s in students if s.major_id == m.id]
        m_req = m_comp = m_done_s = 0
        for s in m_students:
            st_tasks = tasks_by_student.get(s.id, [])
            r = sum(t.required_count for t in st_tasks)
            c = sum(t.completed_count for t in st_tasks)
            m_req += r
            m_comp += c
            if r > 0 and c >= r:
                m_done_s += 1
        major_progress.append({
            "major_id": m.id,
            "major_name": m.name,
            "student_count": len(m_students),
            "completed_students": m_done_s,
            "required_draws": m_req,
            "completed_draws": m_comp,
            "rate": round(m_comp * 100.0 / m_req, 1) if m_req else 0.0,
            "extra_quota_count": m.extra_quota_count,
            "extra_draw_per_student": max(1, m.extra_draw_per_student or 1),
            "extra_quota_mode": m.extra_quota_mode.value,
            "extra_quota_locked": m.extra_quota_locked,
        })

    direction_progress = []
    for d in directions:
        d_mentors = [mt for mt in mentors if mt.direction_id == d.id]
        d_tasks = [t for t in tasks_by_dir.get(d.id, []) if t.student_id in active_student_ids]
        req = sum(t.required_count for t in d_tasks)
        comp = sum(t.completed_count for t in d_tasks)
        direction_progress.append({
            "direction_id": d.id,
            "direction_name": d.name,
            "mentor_count": len(d_mentors),
            "required_draws": req,
            "completed_draws": comp,
            "remaining_draws": max(0, req - comp),
            "min_sum": sum(mt.min_students for mt in d_mentors),
            "max_sum": sum(mt.max_students for mt in d_mentors),
            "base_tickets": d.base_tickets_count,
            "extra_tickets": d.extra_tickets_count,
            "pool_generated": d.pool_generated,
            "remaining_tickets": d.remaining_tickets_count,
            "rate": round(comp * 100.0 / req, 1) if req else 0.0,
        })

    return {
        "activity": _ser_activity(act),
        "overview": {
            "total_students": len(students),
            "simulated_students": sum(1 for s in students if s.is_simulated),
            "total_mentors": len(mentors),
            "simulated_mentors": sum(1 for mt in mentors if mt.is_simulated),
            "total_required_draws": total_required,
            "total_completed_draws": total_drawn,
            "total_remaining_draws": max(0, total_required - total_drawn),
            "overall_rate": round(total_drawn * 100.0 / total_required, 1) if total_required else 0.0,
            "completed_students": completed_students,
            "partial_students": partial_students,
            "not_started_students": not_started_students,
        },
        "major_progress": major_progress,
        "direction_progress": direction_progress,
    }


@router.get("/activities/{activity_id}/qrcode")
def get_activity_qrcode(
    activity_id: int,
    request: Request,
    _admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    act = _get_activity_or_404(db, activity_id)
    base_url = settings.PUBLIC_BASE_URL.rstrip("/")
    if not base_url or "localhost" in base_url:
        # 若未显式配置域名，回退使用当前请求 Host
        forwarded_proto = request.headers.get("x-forwarded-proto", request.url.scheme)
        host = request.headers.get("x-forwarded-host", request.headers.get("host", ""))
        if host:
            base_url = f"{forwarded_proto}://{host}"
    # 使用统一无 slug 入口链接，一套二维码贯穿今晚预演与明早 11:30 正式切换
    entry_url = f"{base_url}/login"
    return {
        "activity_id": act.id,
        "activity_name": act.name,
        "is_demo": act.is_demo,
        "academic_year": act.academic_year,
        "start_at": act.start_at.isoformat() if act.start_at else None,
        "end_at": act.end_at.isoformat() if act.end_at else None,
        "entry_url": entry_url,
        "qr_png_base64": generate_qr_png_base64(entry_url),
    }


@router.post("/activities/{activity_id}/precheck")
def precheck_activity(
    activity_id: int,
    _admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    try:
        return run_activity_precheck(db, activity_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/activities/{activity_id}/publish")
def publish_activity(
    activity_id: int,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    is_pg = db.get_bind().dialect.name == "postgresql"
    act_stmt = select(Activity).where(Activity.id == activity_id)
    if is_pg:
        act_stmt = act_stmt.with_for_update()
    act = db.scalar(act_stmt)
    if not act:
        raise HTTPException(status_code=404, detail="活动不存在")
    if not act.is_demo:
        raise HTTPException(
            status_code=400,
            detail="正式活动请使用「一键切换为正式抽签（归档预演）」接口发布，以确保预演场同步归档并隔离旧凭证",
        )
    if act.status not in (ActivityStatus.DRAFT, ActivityStatus.READY):
        raise HTTPException(status_code=400, detail=f"当前状态 {act.status.value} 不可执行发布")

    check = run_activity_precheck(db, activity_id)
    if not check["all_passed"]:
        raise HTTPException(status_code=400, detail={"message": "预检查未通过，请先修复问题", "precheck": check})
    if not check["pools_ready"]:
        raise HTTPException(status_code=400, detail={"message": "尚有方向的签池未生成，请先前往「签池管理」生成全部方向签池", "precheck": check})

    now = utcnow()
    act.status = ActivityStatus.ACTIVE
    act.published_at = now
    act.locked_at = now
    # 发布时强制锁定所有配置了额外抽签资格的专业名单
    for maj in db.scalars(select(Major).where(Major.activity_id == act.id)).all():
        if maj.extra_quota_count > 0:
            maj.extra_quota_locked = True
    log_audit(
        db,
        activity_id=act.id,
        actor_type="ADMIN",
        actor_id=admin.id,
        actor_name=admin.username,
        action="ACTIVITY_PUBLISH",
        target_type="ACTIVITY",
        target_id=act.id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
        detail={"locked_at": now.isoformat(), "checks_passed": True},
    )
    db.commit()
    return _ser_activity(act)


def _transition_status(
    db: Session,
    request: Request,
    admin: Admin,
    activity_id: int,
    allowed: tuple[ActivityStatus, ...],
    target: ActivityStatus,
    action: str,
) -> dict:
    act = _get_activity_or_404(db, activity_id)
    if act.status not in allowed:
        raise HTTPException(status_code=400, detail=f"当前状态 {act.status.value} 不允许切换至 {target.value}")
    old = act.status.value
    act.status = target
    log_audit(
        db,
        activity_id=act.id,
        actor_type="ADMIN",
        actor_id=admin.id,
        actor_name=admin.username,
        action=action,
        target_type="ACTIVITY",
        target_id=act.id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
        detail={"from": old, "to": target.value},
    )
    db.commit()
    return _ser_activity(act)


@router.post("/activities/{activity_id}/activate-formal")
def activate_formal_activity(
    activity_id: int,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """一键切换为正式抽签场：校验预检查通过后，自动归档所有运行中/已结束的预演场，并正式发布目标活动。"""
    is_pg = db.get_bind().dialect.name == "postgresql"
    act_stmt = select(Activity).where(Activity.id == activity_id)
    if is_pg:
        act_stmt = act_stmt.with_for_update()
    act = db.scalar(act_stmt)
    if not act:
        raise HTTPException(status_code=404, detail="活动不存在")
    if act.is_demo:
        raise HTTPException(status_code=400, detail="演示/预演活动不可作为正式场次一键切换")
    if act.status not in (ActivityStatus.DRAFT, ActivityStatus.READY):
        raise HTTPException(status_code=400, detail=f"当前状态 {act.status.value} 不可执行正式切换")

    check = run_activity_precheck(db, activity_id)
    if not check["all_passed"]:
        raise HTTPException(status_code=400, detail={"message": "预检查未通过，请先修复问题", "precheck": check})
    if not check["pools_ready"]:
        raise HTTPException(status_code=400, detail={"message": "尚有方向的签池未生成，请先前往「签池管理」生成全部方向签池", "precheck": check})

    # 自动归档所有旧的演示/预演场次（完整保留预演记录但前台彻底切换）
    archived_ids: list[int] = []
    demo_stmt = select(Activity).where(
        Activity.is_demo.is_(True),
        Activity.id != act.id,
        Activity.status.in_((ActivityStatus.ACTIVE, ActivityStatus.PAUSED, ActivityStatus.ENDED)),
    )
    if is_pg:
        demo_stmt = demo_stmt.with_for_update()
    demo_acts = db.scalars(demo_stmt).all()
    for da in demo_acts:
        da.status = ActivityStatus.ARCHIVED
        archived_ids.append(da.id)

    now = utcnow()
    act.status = ActivityStatus.ACTIVE
    act.published_at = now
    act.locked_at = now
    for maj in db.scalars(select(Major).where(Major.activity_id == act.id)).all():
        if maj.extra_quota_count > 0:
            maj.extra_quota_locked = True

    log_audit(
        db,
        activity_id=act.id,
        actor_type="ADMIN",
        actor_id=admin.id,
        actor_name=admin.username,
        action="ACTIVITY_ACTIVATE_FORMAL",
        target_type="ACTIVITY",
        target_id=act.id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
        detail={"locked_at": now.isoformat(), "archived_demo_ids": archived_ids},
    )
    db.commit()
    return {"message": "已切换为正式抽签并归档预演场次", "archived_demo_ids": archived_ids, "activity": _ser_activity(act)}


@router.post("/activities/{activity_id}/pause")
def pause_activity(activity_id: int, request: Request, admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    return _transition_status(db, request, admin, activity_id, (ActivityStatus.ACTIVE,), ActivityStatus.PAUSED, "ACTIVITY_PAUSE")


@router.post("/activities/{activity_id}/resume")
def resume_activity(activity_id: int, request: Request, admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    return _transition_status(db, request, admin, activity_id, (ActivityStatus.PAUSED,), ActivityStatus.ACTIVE, "ACTIVITY_RESUME")


@router.post("/activities/{activity_id}/end")
def end_activity(activity_id: int, request: Request, admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    return _transition_status(db, request, admin, activity_id, (ActivityStatus.ACTIVE, ActivityStatus.PAUSED), ActivityStatus.ENDED, "ACTIVITY_END")


@router.post("/activities/{activity_id}/archive")
def archive_activity(activity_id: int, request: Request, admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    return _transition_status(db, request, admin, activity_id, (ActivityStatus.ENDED, ActivityStatus.DRAFT, ActivityStatus.READY), ActivityStatus.ARCHIVED, "ACTIVITY_ARCHIVE")


@router.post("/activities/{activity_id}/unarchive")
def unarchive_activity(activity_id: int, request: Request, admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    """将已归档活动安全退回「已结束（ENDED）」状态：抽签继续锁定不可抽，但开放学生端与导师端只读登录查询。"""
    return _transition_status(db, request, admin, activity_id, (ActivityStatus.ARCHIVED,), ActivityStatus.ENDED, "ACTIVITY_UNARCHIVE")


@router.get("/activities/{activity_id}/makeup-draw/preview")
def makeup_draw_preview(
    activity_id: int,
    _admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    try:
        return get_makeup_draw_preview(db, activity_id)
    except BusinessError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.post("/activities/{activity_id}/makeup-draw")
def makeup_draw(
    activity_id: int,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    try:
        return perform_admin_makeup_draw(
            db,
            activity_id=activity_id,
            admin_id=admin.id,
            admin_name=admin.username,
            ip_address=get_client_ip(request),
        )
    except BusinessError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/activities/{activity_id}/pools")
def get_pools(activity_id: int, _admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    _get_activity_or_404(db, activity_id)
    directions = db.scalars(
        select(Direction).where(Direction.activity_id == activity_id).order_by(Direction.sort_order, Direction.id)
    ).all()
    mentors = db.scalars(select(Mentor).where(Mentor.activity_id == activity_id, Mentor.is_participating.is_(True))).all()
    task_rows = db.execute(
        select(StudentDirectionTask.direction_id, StudentDirectionTask.student_id, StudentDirectionTask.required_count)
        .join(Student, Student.id == StudentDirectionTask.student_id)
        .where(StudentDirectionTask.activity_id == activity_id, Student.is_active.is_(True))
    ).all()
    req_map: dict[int, int] = {}
    s_rem_by_dir: dict[int, dict[int, int]] = {}
    for did, sid, rcnt in task_rows:
        if rcnt and rcnt > 0:
            req_map[did] = req_map.get(did, 0) + int(rcnt)
            s_rem_by_dir.setdefault(did, {})[sid] = int(rcnt)

    items = []
    for d in directions:
        d_m = [m for m in mentors if m.direction_id == d.id]
        req = req_map.get(d.id, 0)
        l_sum = sum(m.min_students for m in d_m)
        u_sum = sum(m.max_students for m in d_m)
        specs = [MentorQuotaSpec(m.id, m.min_students, m.max_students, Decimal(str(m.weight))) for m in d_m]
        mentor_groups = {m.id: (m.sub_group or "").strip() for m in d_m}
        s_rem = s_rem_by_dir.get(d.id, {})
        feasible, infeasible_reason = validate_direction_feasibility(
            specs,
            req,
            enforce_group_mutex=d.enforce_group_mutex,
            mentor_groups=mentor_groups,
            student_rem=s_rem,
        )
        grp_counts: dict[str, int] = {}
        for m in d_m:
            sg = (m.sub_group or "").strip()
            if sg:
                grp_counts[sg] = grp_counts.get(sg, 0) + 1
        group_summary = [
            {"group": g, "mentors": cnt}
            for g, cnt in sorted(grp_counts.items(), key=lambda x: (int(x[0]) if x[0].isdigit() else 999, x[0]))
        ]
        items.append({
            "direction_id": d.id,
            "code": d.code,
            "name": d.name,
            "enforce_group_mutex": d.enforce_group_mutex,
            "group_summary": group_summary,
            "mentor_count": len(d_m),
            "required_tickets": req,
            "min_capacity_sum": l_sum,
            "max_capacity_sum": u_sum,
            "expected_base": l_sum,
            "expected_extra": req - l_sum if feasible else None,
            "feasible": feasible,
            "infeasible_reason": infeasible_reason,
            "pool_generated": d.pool_generated,
            "pre_assigned_count": d.pre_assigned_count,
            "base_tickets_count": d.base_tickets_count,
            "extra_tickets_count": d.extra_tickets_count,
            "drawn_tickets_count": d.drawn_tickets_count,
            "remaining_tickets_count": d.remaining_tickets_count,
            "pool_commitment_hash": d.pool_commitment_hash or "",
            "pool_generated_at": d.pool_generated_at.isoformat() if d.pool_generated_at else None,
        })
    return items


@router.get("/activities/{activity_id}/pools/{direction_id}/tickets")
def get_direction_pool_detail(
    activity_id: int,
    direction_id: int,
    _admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    d = db.scalar(select(Direction).where(Direction.activity_id == activity_id, Direction.id == direction_id))
    if not d:
        raise HTTPException(status_code=404, detail="方向不存在")
    mentors = db.scalars(
        select(Mentor).where(Mentor.activity_id == activity_id, Mentor.direction_id == direction_id).order_by(Mentor.mentor_code)
    ).all()
    ticket_counts = db.execute(
        select(PoolTicket.mentor_id, PoolTicket.ticket_type, PoolTicket.status, func.count(PoolTicket.id))
        .where(PoolTicket.activity_id == activity_id, PoolTicket.direction_id == direction_id)
        .group_by(PoolTicket.mentor_id, PoolTicket.ticket_type, PoolTicket.status)
    ).all()
    stats: dict[int, dict[str, int]] = {}
    for mid, ttype, st, cnt in ticket_counts:
        rec = stats.setdefault(mid, {"pre_assigned": 0, "base": 0, "extra": 0, "drawn": 0, "available": 0})
        if ttype.value == "PRE_ASSIGNED":
            rec["pre_assigned"] += cnt
        elif ttype.value == "BASE":
            rec["base"] += cnt
        else:
            rec["extra"] += cnt
        if st.value == "DRAWN":
            rec["drawn"] += cnt
        else:
            rec["available"] += cnt

    return {
        "direction_id": d.id,
        "direction_name": d.name,
        "pool_generated": d.pool_generated,
        "pool_commitment_hash": d.pool_commitment_hash or "",
        "mentors": [
            {
                "mentor_id": m.id,
                "mentor_code": m.mentor_code,
                "name": m.name,
                "college": m.college,
                "title": m.title,
                "sub_group": m.sub_group or "",
                "min_students": m.min_students,
                "max_students": m.max_students,
                "weight": float(m.weight),
                "is_participating": m.is_participating,
                "is_simulated": m.is_simulated,
                "pre_assigned_tickets": stats.get(m.id, {}).get("pre_assigned", 0),
                "base_tickets": stats.get(m.id, {}).get("base", 0),
                "extra_tickets": stats.get(m.id, {}).get("extra", 0),
                "allocated_tickets": m.allocated_tickets,
                "drawn_count": stats.get(m.id, {}).get("drawn", 0),
                "available_count": stats.get(m.id, {}).get("available", 0),
            }
            for m in mentors
        ],
    }


@router.post("/activities/{activity_id}/pools/generate")
def generate_pools(
    activity_id: int,
    body: GeneratePoolsRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    try:
        res = generate_pools_for_activity(
            db,
            activity_id=activity_id,
            direction_id=body.direction_id,
            actor_id=admin.id,
            actor_name=admin.username,
            ip_address=get_client_ip(request),
        )
        db.commit()
        return {"message": "签池生成成功", "directions": res}
    except BusinessError as exc:
        db.rollback()
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.post("/activities/{activity_id}/simulations/run")
def execute_simulation(
    activity_id: int,
    body: SimulationRunRequest,
    request: Request,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    _get_activity_or_404(db, activity_id)
    run = run_simulation(db, activity_id=activity_id, admin_id=admin.id, rounds=body.rounds)
    log_audit(
        db,
        activity_id=activity_id,
        actor_type="ADMIN",
        actor_id=admin.id,
        actor_name=admin.username,
        action="SIMULATION_RUN",
        target_type="SIMULATION_RUN",
        target_id=run.id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
        detail={"rounds": run.rounds, "all_passed": run.all_passed},
    )
    db.commit()
    return {
        "id": run.id,
        "mode": run.mode.value,
        "rounds": run.rounds,
        "all_passed": run.all_passed,
        "created_at": run.created_at.isoformat(),
        "summary": json.loads(run.summary_json),
        "sample": json.loads(run.sample_json),
    }


@router.get("/activities/{activity_id}/simulations")
def list_simulations(activity_id: int, _admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    runs = db.scalars(
        select(SimulationRun).where(SimulationRun.activity_id == activity_id).order_by(SimulationRun.id.desc()).limit(20)
    ).all()
    return [
        {
            "id": r.id,
            "mode": r.mode.value,
            "rounds": r.rounds,
            "all_passed": r.all_passed,
            "created_at": r.created_at.isoformat(),
            "summary": json.loads(r.summary_json),
            "sample": json.loads(r.sample_json),
        }
        for r in runs
    ]


@router.get("/activities/{activity_id}/results/by-student")
def results_by_student(
    activity_id: int,
    major_id: int | None = Query(default=None),
    keyword: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    _admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    q = select(Student).where(Student.activity_id == activity_id, Student.is_active.is_(True))
    if major_id:
        q = q.where(Student.major_id == major_id)
    if keyword.strip():
        kw = f"%{keyword.strip()}%"
        q = q.where((Student.name.ilike(kw)) | (Student.student_no.ilike(kw)))
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    students = db.scalars(q.order_by(Student.major_id, Student.student_no).offset((page - 1) * page_size).limit(page_size)).all()

    majors = {m.id: m for m in db.scalars(select(Major).where(Major.activity_id == activity_id)).all()}
    directions = {d.id: d for d in db.scalars(select(Direction).where(Direction.activity_id == activity_id)).all()}
    sids = [s.id for s in students]
    tasks = db.scalars(select(StudentDirectionTask).where(StudentDirectionTask.student_id.in_(sids))).all() if sids else []
    recs = db.scalars(select(DrawRecord).where(DrawRecord.student_id.in_(sids)).order_by(DrawRecord.direction_id, DrawRecord.draw_seq)).all() if sids else []
    mids = {r.mentor_id for r in recs}
    mentors = {m.id: m for m in (db.scalars(select(Mentor).where(Mentor.id.in_(mids))).all() if mids else [])}

    items = []
    for s in students:
        st_tasks = [t for t in tasks if t.student_id == s.id]
        st_recs = [r for r in recs if r.student_id == s.id]
        items.append({
            "student_id": s.id,
            "student_no": s.student_no,
            "name": s.name,
            "class_name": s.class_name or "",
            "phone": s.phone or "",
            "email": s.email or "",
            "major_name": majors[s.major_id].name if s.major_id in majors else "",
            "is_simulated": s.is_simulated,
            "required_count": sum(t.required_count for t in st_tasks),
            "completed_count": sum(t.completed_count for t in st_tasks),
            "completed_all_at": s.completed_all_at.isoformat() if s.completed_all_at else None,
            "mentors": [
                {
                    "direction_name": directions[r.direction_id].name if r.direction_id in directions else "",
                    "mentor_code": mentors[r.mentor_id].mentor_code if r.mentor_id in mentors else "",
                    "mentor_name": mentors[r.mentor_id].name if r.mentor_id in mentors else "",
                    "college": mentors[r.mentor_id].college if r.mentor_id in mentors else "",
                    "title": mentors[r.mentor_id].title if r.mentor_id in mentors else "",
                    "sub_group": (mentors[r.mentor_id].sub_group or "") if r.mentor_id in mentors else "",
                    "mentor_email": (mentors[r.mentor_id].email or "") if r.mentor_id in mentors else "",
                    "mentor_phone": (mentors[r.mentor_id].phone or "") if r.mentor_id in mentors else "",
                    "mentor_office": (mentors[r.mentor_id].office or "") if r.mentor_id in mentors else "",
                    "source": r.source.value,
                    "remark": r.remark or "",
                    "drawn_at": r.created_at.isoformat(),
                }
                for r in st_recs
            ],
        })
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/activities/{activity_id}/results/by-mentor")
def results_by_mentor(
    activity_id: int,
    direction_id: int | None = Query(default=None),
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
        q = q.where((Mentor.name.ilike(kw)) | (Mentor.mentor_code.ilike(kw)) | (Mentor.college.ilike(kw)))
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    mentors = db.scalars(q.order_by(Mentor.direction_id, Mentor.mentor_code).offset((page - 1) * page_size).limit(page_size)).all()
    directions = {d.id: d for d in db.scalars(select(Direction).where(Direction.activity_id == activity_id)).all()}
    majors = {m.id: m for m in db.scalars(select(Major).where(Major.activity_id == activity_id)).all()}
    mids = [m.id for m in mentors]
    recs = db.scalars(select(DrawRecord).where(DrawRecord.mentor_id.in_(mids))).all() if mids else []
    sids = {r.student_id for r in recs}
    students = {s.id: s for s in (db.scalars(select(Student).where(Student.id.in_(sids))).all() if sids else [])}

    items = []
    for mt in mentors:
        m_recs = [r for r in recs if r.mentor_id == mt.id]
        items.append({
            "mentor_id": mt.id,
            "mentor_code": mt.mentor_code,
            "name": mt.name,
            "direction_name": directions[mt.direction_id].name if mt.direction_id in directions else "",
            "college": mt.college,
            "title": mt.title,
            "sub_group": mt.sub_group or "",
            "email": mt.email or "",
            "phone": mt.phone or "",
            "office": mt.office or "",
            "min_students": mt.min_students,
            "max_students": mt.max_students,
            "allocated_tickets": mt.allocated_tickets,
            "drawn_count": len(m_recs),
            "is_simulated": mt.is_simulated,
            "students": [
                {
                    "student_no": students[r.student_id].student_no if r.student_id in students else "",
                    "student_name": students[r.student_id].name if r.student_id in students else "",
                    "class_name": (students[r.student_id].class_name or "") if r.student_id in students else "",
                    "phone": (students[r.student_id].phone or "") if r.student_id in students else "",
                    "email": (students[r.student_id].email or "") if r.student_id in students else "",
                    "major_name": majors[r.major_id].name if r.major_id in majors else "",
                    "source": r.source.value,
                    "remark": r.remark or "",
                    "drawn_at": r.created_at.isoformat(),
                }
                for r in m_recs
            ],
        })
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/activities/{activity_id}/results/statistics")
def results_statistics(activity_id: int, _admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    _get_activity_or_404(db, activity_id)
    directions = db.scalars(select(Direction).where(Direction.activity_id == activity_id).order_by(Direction.sort_order, Direction.id)).all()
    mentors = db.scalars(select(Mentor).where(Mentor.activity_id == activity_id, Mentor.is_participating.is_(True))).all()
    recs = db.scalars(select(DrawRecord).where(DrawRecord.activity_id == activity_id)).all()

    mentor_assigned: dict[int, int] = {}
    for r in recs:
        mentor_assigned[r.mentor_id] = mentor_assigned.get(r.mentor_id, 0) + 1

    dir_rows = []
    global_dist: dict[str, int] = {}
    for d in directions:
        d_m = [m for m in mentors if m.direction_id == d.id]
        dist: dict[str, int] = {}
        for m in d_m:
            c = str(mentor_assigned.get(m.id, 0))
            dist[c] = dist.get(c, 0) + 1
            global_dist[c] = global_dist.get(c, 0) + 1
        dir_rows.append({
            "direction_id": d.id,
            "direction_name": d.name,
            "mentor_count": len(d_m),
            "base_tickets": d.base_tickets_count,
            "extra_tickets": d.extra_tickets_count,
            "drawn_count": sum(mentor_assigned.get(m.id, 0) for m in d_m),
            "remaining_tickets": d.remaining_tickets_count,
            "distribution": dict(sorted(dist.items(), key=lambda x: int(x[0]))),
        })

    return {
        "total_relations": len(recs),
        "total_mentors": len(mentors),
        "global_distribution": dict(sorted(global_dist.items(), key=lambda x: int(x[0]))),
        "directions": dir_rows,
    }


@router.get("/activities/{activity_id}/exports/{report_type}")
def export_report(
    activity_id: int,
    report_type: str,
    _admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    act = _get_activity_or_404(db, activity_id)
    try:
        filename, content = export_report_excel(db, act, report_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    encoded = quote(filename)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{encoded}"},
    )


@router.get("/audit-logs")
def list_audit_logs(
    activity_id: int | None = Query(default=None),
    action: str = Query(default=""),
    keyword: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=200),
    _admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    q = select(AuditLog)
    if activity_id is not None:
        q = q.where(AuditLog.activity_id == activity_id)
    if action.strip():
        q = q.where(AuditLog.action == action.strip())
    if keyword.strip():
        kw = f"%{keyword.strip()}%"
        q = q.where(
            (AuditLog.actor_name.ilike(kw))
            | (AuditLog.detail_json.ilike(kw))
            | (AuditLog.request_id.ilike(kw))
        )
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = db.scalars(q.order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": r.id,
                "activity_id": r.activity_id,
                "actor_type": r.actor_type,
                "actor_name": r.actor_name,
                "action": r.action,
                "target_type": r.target_type,
                "target_id": r.target_id,
                "request_id": r.request_id,
                "ip_address": r.ip_address,
                "detail": json.loads(r.detail_json or "{}"),
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
    }
