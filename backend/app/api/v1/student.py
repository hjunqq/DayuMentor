import hashlib

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_student, get_request_id
from app.api.v1.public import _build_fairness_public_summary
from app.core.database import get_db
from app.models.entities import (
    Activity,
    Direction,
    DrawRecord,
    Major,
    Mentor,
    PoolTicket,
    Student,
    StudentDirectionTask,
)
from app.schemas import StudentDrawRequest, StudentSelfContactUpdateRequest
from app.services.audit_service import log_audit
from app.services.draw_service import BusinessError, perform_student_draw

router = APIRouter(prefix="/api/v1/student", tags=["student"])


def _build_student_overview(db: Session, student: Student) -> dict:
    activity = db.get(Activity, student.activity_id)
    major = db.get(Major, student.major_id)
    if not activity or not major:
        raise HTTPException(status_code=404, detail="活动或专业信息不存在")

    tasks = db.scalars(
        select(StudentDirectionTask)
        .where(StudentDirectionTask.student_id == student.id, StudentDirectionTask.required_count > 0)
    ).all()
    directions = {
        d.id: d
        for d in db.scalars(select(Direction).where(Direction.activity_id == activity.id)).all()
    }
    records = db.scalars(
        select(DrawRecord)
        .where(DrawRecord.activity_id == activity.id, DrawRecord.student_id == student.id)
        .order_by(DrawRecord.direction_id, DrawRecord.draw_seq)
    ).all()
    mentor_ids = {r.mentor_id for r in records}
    mentors = {
        m.id: m
        for m in (db.scalars(select(Mentor).where(Mentor.id.in_(mentor_ids))).all() if mentor_ids else [])
    }
    ticket_ids = {r.ticket_id for r in records}
    tickets = {
        t.id: t
        for t in (db.scalars(select(PoolTicket).where(PoolTicket.id.in_(ticket_ids))).all() if ticket_ids else [])
    }

    recs_by_dir: dict[int, list[dict]] = {}
    for rec in records:
        mt = mentors.get(rec.mentor_id)
        d = directions.get(rec.direction_id)
        tk = tickets.get(rec.ticket_id)
        recs_by_dir.setdefault(rec.direction_id, []).append({
            "record_id": rec.id,
            "request_id": rec.request_id,
            "ticket_code": tk.ticket_code if tk else "",
            "draw_seq": rec.draw_seq,
            "direction_id": rec.direction_id,
            "direction_name": d.name if d else "",
            "mentor_code": mt.mentor_code if mt else "",
            "mentor_name": mt.name if mt else "",
            "mentor_college": mt.college if mt else "",
            "mentor_title": mt.title if mt else "",
            "mentor_sub_group": (mt.sub_group or "") if mt else "",
            "mentor_email": (mt.email or "") if mt else "",
            "mentor_phone": (mt.phone or "") if mt else "",
            "mentor_office": (mt.office or "") if mt else "",
            "source": rec.source.value,
            "remark": rec.remark or "",
            "drawn_at": rec.created_at.isoformat(),
        })

    # 绝不向学生端暴露任何未抽导师剩余明细、他人信息或导师上下限
    direction_items = []
    sorted_tasks = sorted(tasks, key=lambda t: (directions[t.direction_id].sort_order if t.direction_id in directions else 999, t.direction_id))
    for t in sorted_tasks:
        d = directions.get(t.direction_id)
        if not d:
            continue
        drawn_list = recs_by_dir.get(t.direction_id, [])
        direction_items.append({
            "direction_id": d.id,
            "direction_code": d.code,
            "direction_name": d.name,
            "enforce_group_mutex": d.enforce_group_mutex,
            "required_count": t.required_count,
            "completed_count": t.completed_count,
            "remaining_count": max(0, t.required_count - t.completed_count),
            "is_completed": t.completed_count >= t.required_count,
            "records": drawn_list,
        })

    total_required = sum(t.required_count for t in sorted_tasks)
    total_completed = sum(t.completed_count for t in sorted_tasks)

    return {
        "activity": {
            "id": activity.id,
            "name": activity.name,
            "public_slug": activity.public_slug,
            "academic_year": activity.academic_year,
            "description": activity.description,
            "rules_text": activity.rules_text,
            "status": activity.status.value,
            "is_demo": activity.is_demo,
            "start_at": activity.start_at.isoformat() if activity.start_at else None,
            "end_at": activity.end_at.isoformat() if activity.end_at else None,
            "published_at": activity.published_at.isoformat() if activity.published_at else None,
            "locked_at": activity.locked_at.isoformat() if activity.locked_at else None,
            "pool_commitment_hash": activity.pool_commitment_hash or "",
        },
        "student": {
            "id": student.id,
            "student_no": student.student_no,
            "name": student.name,
            "class_name": student.class_name,
            "major_name": major.name,
            "major_full_name": major.full_name or major.name,
            "phone": student.phone or "",
            "email": student.email or "",
            "is_simulated": student.is_simulated,
            "completed_all_at": student.completed_all_at.isoformat() if student.completed_all_at else None,
        },
        "summary": {
            "total_required": total_required,
            "total_completed": total_completed,
            "total_remaining": max(0, total_required - total_completed),
            "all_completed": total_required > 0 and total_completed >= total_required,
        },
        "directions": direction_items,
        "fairness": _build_fairness_public_summary(db, activity),
    }


@router.get("/me/overview")
def student_overview(student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    return _build_student_overview(db, student)


@router.get("/me/directions/{direction_id}")
def student_direction_detail(
    direction_id: int,
    student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    ov = _build_student_overview(db, student)
    target = next((x for x in ov["directions"] if x["direction_id"] == direction_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="未找到您在当前方向下的抽签任务")
    next_dir = next((x for x in ov["directions"] if x["direction_id"] != direction_id and not x["is_completed"]), None)
    return {
        "activity": ov["activity"],
        "student": ov["student"],
        "summary": ov["summary"],
        "direction": target,
        "next_incomplete_direction": (
            {"direction_id": next_dir["direction_id"], "direction_name": next_dir["direction_name"]}
            if next_dir else None
        ),
    }


@router.post("/draw")
def student_draw(
    body: StudentDrawRequest,
    request: Request,
    student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    try:
        return perform_student_draw(
            db,
            student_id=student.id,
            direction_id=body.direction_id,
            idempotency_key=body.idempotency_key,
            expected_seq=body.expected_seq,
            request_id=get_request_id(request),
            client_ip=get_client_ip(request),
            user_agent=request.headers.get("user-agent", ""),
        )
    except BusinessError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/me/result")
def student_final_result(student: Student = Depends(get_current_student), db: Session = Depends(get_db)):
    ov = _build_student_overview(db, student)
    all_records = []
    for d in ov["directions"]:
        all_records.extend(d["records"])
    digest_seed = "|".join(
        f"{student.student_no}:{r['direction_id']}:{r['mentor_code']}:{r['request_id']}"
        for r in all_records
    )
    verify_code = hashlib.sha256(digest_seed.encode("utf-8")).hexdigest()[:12].upper() if all_records else ""
    return {
        **ov,
        "records": all_records,
        "verify_code": verify_code,
    }


@router.put("/me/contact")
def student_update_self_contact(
    body: StudentSelfContactUpdateRequest,
    request: Request,
    student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    email = (body.email or "").strip()
    if email and "@" not in email:
        raise HTTPException(status_code=400, detail="电子邮箱格式不正确")
    phone = (body.phone or "").strip()
    student.phone = phone
    student.email = email
    log_audit(
        db,
        activity_id=student.activity_id,
        actor_type="STUDENT",
        actor_id=student.id,
        actor_name=f"{student.name}({student.student_no})",
        action="STUDENT_SELF_CONTACT_UPDATE",
        target_type="STUDENT",
        target_id=student.id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
        detail={"phone_set": bool(phone), "email": email},
    )
    db.commit()
    return {"message": "联系方式已保存，指导教师可同步查看", "phone": student.phone, "email": student.email}
