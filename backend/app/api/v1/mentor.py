from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_mentor, get_request_id
from app.core.database import get_db
from app.core.security import encrypt_access_code, hash_access_code
from app.models.entities import (
    Activity,
    Direction,
    DrawRecord,
    Major,
    Mentor,
    PoolTicket,
    Student,
)
from app.schemas import MentorSelfContactUpdateRequest
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/v1/mentor", tags=["mentor"])


def _build_mentor_overview(db: Session, mentor: Mentor) -> dict:
    activity = db.get(Activity, mentor.activity_id)
    direction = db.get(Direction, mentor.direction_id)
    if not activity or not direction:
        raise HTTPException(status_code=404, detail="活动或方向信息不存在")

    # 严格只查询本人名下的已分配学生
    records = db.scalars(
        select(DrawRecord)
        .where(
            DrawRecord.activity_id == mentor.activity_id,
            DrawRecord.mentor_id == mentor.id,
        )
        .order_by(DrawRecord.created_at, DrawRecord.id)
    ).all()
    sids = {r.student_id for r in records}
    students = {
        s.id: s
        for s in (db.scalars(select(Student).where(Student.id.in_(sids))).all() if sids else [])
    }
    majors = {
        m.id: m
        for m in db.scalars(select(Major).where(Major.activity_id == mentor.activity_id)).all()
    }
    tids = {r.ticket_id for r in records}
    tickets = {
        t.id: t
        for t in (db.scalars(select(PoolTicket).where(PoolTicket.id.in_(tids))).all() if tids else [])
    }

    stu_items = []
    for rec in records:
        st = students.get(rec.student_id)
        mj = majors.get(rec.major_id)
        tk = tickets.get(rec.ticket_id)
        if not st:
            continue
        stu_items.append({
            "record_id": rec.id,
            "draw_seq": rec.draw_seq,
            "ticket_code": tk.ticket_code if tk else "",
            "source": rec.source.value,
            "drawn_at": rec.created_at.isoformat(),
            "student_no": st.student_no,
            "name": st.name,
            "major_name": mj.name if mj else "",
            "major_full_name": (mj.full_name or mj.name) if mj else "",
            "class_name": st.class_name or "",
            "phone": st.phone or "",
            "email": st.email or "",
        })

    return {
        "activity": {
            "id": activity.id,
            "name": activity.name,
            "public_slug": activity.public_slug,
            "academic_year": activity.academic_year,
            "status": activity.status.value,
            "is_demo": activity.is_demo,
            "pool_commitment_hash": activity.pool_commitment_hash or "",
        },
        "mentor": {
            "id": mentor.id,
            "mentor_code": mentor.mentor_code,
            "name": mentor.name,
            "college": mentor.college,
            "title": mentor.title,
            "direction_name": direction.name,
            "sub_group": mentor.sub_group or "",
            "email": mentor.email or "",
            "phone": mentor.phone or "",
            "office": mentor.office or "",
            "min_students": mentor.min_students,
            "max_students": mentor.max_students,
            "allocated_tickets": mentor.allocated_tickets,
            "drawn_count": len(stu_items),
            "is_simulated": mentor.is_simulated,
            "last_login_at": mentor.last_login_at.isoformat() if mentor.last_login_at else None,
        },
        "students": stu_items,
    }


@router.get("/me/overview")
def mentor_overview(mentor: Mentor = Depends(get_current_mentor), db: Session = Depends(get_db)):
    return _build_mentor_overview(db, mentor)


@router.put("/me/contact")
def mentor_update_self_contact(
    body: MentorSelfContactUpdateRequest,
    request: Request,
    mentor: Mentor = Depends(get_current_mentor),
    db: Session = Depends(get_db),
):
    email = (body.email or "").strip()
    if email and "@" not in email:
        raise HTTPException(status_code=400, detail="电子邮箱格式不正确")
    phone = (body.phone or "").strip()
    office = (body.office or "").strip()
    mentor.email = email
    mentor.phone = phone
    mentor.office = office

    code_updated = False
    if body.new_access_code is not None and body.new_access_code.strip():
        new_code = body.new_access_code.strip().upper()
        if len(new_code) < 4 or len(new_code) > 32:
            raise HTTPException(status_code=400, detail="个人查询码长度需为 4～32 位")
        mentor.access_code_hash = hash_access_code(new_code)
        mentor.access_code_cipher = encrypt_access_code(new_code)
        code_updated = True

    log_audit(
        db,
        activity_id=mentor.activity_id,
        actor_type="MENTOR",
        actor_id=mentor.id,
        actor_name=f"{mentor.name}({mentor.mentor_code})",
        action="MENTOR_SELF_CONTACT_UPDATE",
        target_type="MENTOR",
        target_id=mentor.id,
        request_id=get_request_id(request),
        ip_address=get_client_ip(request),
        detail={"email": email, "phone_set": bool(phone), "office": office, "code_updated": code_updated},
    )
    db.commit()
    return {
        "message": "联系信息已保存，学生端将同步展示",
        "email": mentor.email,
        "phone": mentor.phone,
        "office": mentor.office,
        "code_updated": code_updated,
    }
