from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import Activity, ActivityStatus, Direction, Mentor

router = APIRouter(tags=["public"])


def _serialize_public_activity(a: Activity) -> dict:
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
    }


def _build_fairness_public_summary(db: Session, act: Activity) -> dict:
    """构建面向学生与公众的宏观阳光公示数据（绝不泄露未抽导师个人余签或他人隐私）。"""
    directions = db.scalars(
        select(Direction)
        .where(Direction.activity_id == act.id, Direction.is_enabled.is_(True))
        .order_by(Direction.sort_order, Direction.id)
    ).all()
    mentors = db.scalars(
        select(Mentor).where(Mentor.activity_id == act.id, Mentor.is_participating.is_(True))
    ).all()
    mentor_counts: dict[int, int] = {}
    group_maps: dict[int, dict[str, int]] = {}
    for m in mentors:
        mentor_counts[m.direction_id] = mentor_counts.get(m.direction_id, 0) + 1
        sg = (m.sub_group or "").strip()
        if sg:
            gm = group_maps.setdefault(m.direction_id, {})
            gm[sg] = gm.get(sg, 0) + 1

    dir_items = []
    tot_req = tot_pre = tot_base = tot_extra = tot_drawn = 0
    for d in directions:
        random_total = d.base_tickets_count + d.extra_tickets_count
        pct = round(d.drawn_tickets_count * 100.0 / d.total_required_tickets, 1) if d.total_required_tickets else 0.0
        tot_req += d.total_required_tickets
        tot_pre += d.pre_assigned_count
        tot_base += d.base_tickets_count
        tot_extra += d.extra_tickets_count
        tot_drawn += d.drawn_tickets_count
        gm = group_maps.get(d.id, {})
        group_counts = [
            {"group": g, "mentors": cnt}
            for g, cnt in sorted(gm.items(), key=lambda x: (int(x[0]) if x[0].isdigit() else 999, x[0]))
        ]
        dir_items.append({
            "direction_id": d.id,
            "code": d.code,
            "name": d.name,
            "mentor_count": mentor_counts.get(d.id, 0),
            "enforce_group_mutex": d.enforce_group_mutex,
            "group_counts": group_counts,
            "min_capacity_sum": d.min_capacity_sum,
            "max_capacity_sum": d.max_capacity_sum,
            "total_required_tickets": d.total_required_tickets,
            "pre_assigned_count": d.pre_assigned_count,
            "random_pool_total": random_total,
            "base_tickets_count": d.base_tickets_count,
            "extra_tickets_count": d.extra_tickets_count,
            "drawn_tickets_count": d.drawn_tickets_count,
            "remaining_random_count": d.remaining_tickets_count,
            "progress_pct": pct,
            "pool_generated": d.pool_generated,
            "pool_generated_at": d.pool_generated_at.isoformat() if d.pool_generated_at else None,
            "direction_pool_hash": d.pool_commitment_hash or "",
        })

    return {
        "activity_id": act.id,
        "activity_name": act.name,
        "public_slug": act.public_slug,
        "status": act.status.value,
        "is_demo": act.is_demo,
        "is_locked": act.status in (ActivityStatus.ACTIVE, ActivityStatus.PAUSED, ActivityStatus.ENDED, ActivityStatus.ARCHIVED),
        "published_at": act.published_at.isoformat() if act.published_at else None,
        "locked_at": act.locked_at.isoformat() if act.locked_at else None,
        "pool_commitment_hash": act.pool_commitment_hash or "",
        "totals": {
            "total_mentors": len(mentors),
            "total_required_tickets": tot_req,
            "total_pre_assigned": tot_pre,
            "total_base_tickets": tot_base,
            "total_extra_tickets": tot_extra,
            "total_random_pool": tot_base + tot_extra,
            "total_drawn": tot_drawn,
            "overall_progress_pct": round(tot_drawn * 100.0 / tot_req, 1) if tot_req else 0.0,
        },
        "guarantees": [
            {
                "title": "密码学真随机熵源（CSPRNG）",
                "desc": "全流程采用操作系统级 secrets.randbelow 无偏安全随机数，彻底消除取模偏差与伪随机种子预测风险；学生抽取阶段每张剩余签严格等概率。",
            },
            {
                "title": "签池前置封存与 SHA-256 指纹",
                "desc": "活动发布前一次性生成全部签池并计算确定性 SHA-256 承诺指纹。一旦发布锁定，系统在数据库与接口层彻底禁止修改规则、重排签池或插入暗箱名额。",
            },
            {
                "title": "跨专业分组互斥与零死局保障",
                "desc": "针对土木工程、工程力学、环境工程等含专业分组的方向，系统在签池生成与在线抽签两阶段均引入 Dinic 最大流全局可行性校验，确保同生不同组且 100% 零死局。",
            },
            {
                "title": "行锁原子事务与防伪存证",
                "desc": "每次抽取均在 PostgreSQL 行级排他锁事务内一次性完成校验、扣减、落库与审计留痕，生成唯一签号与个人防伪存证编码，断网自动幂等恢复且绝不重抽。",
            },
        ],
        "directions": dir_items,
    }


def _resolve_public_activity(db: Session, slug: str | None) -> Activity:
    """解析当前面向学生公开的活动（严格屏蔽 DRAFT 草稿，旧预演归档后自动前向跳转当前 ACTIVE 场次）。"""
    def _find_default_open() -> Activity | None:
        for st in (ActivityStatus.ACTIVE, ActivityStatus.READY, ActivityStatus.PAUSED, ActivityStatus.ENDED):
            act = db.scalar(
                select(Activity).where(Activity.status == st).order_by(Activity.is_demo.asc(), Activity.id.desc())
            )
            if act:
                return act
        return None

    if slug:
        act = db.scalar(select(Activity).where(Activity.public_slug == slug.strip()))
        if not act:
            raise HTTPException(status_code=404, detail="未找到对应的抽签活动")
        if act.status == ActivityStatus.DRAFT:
            raise HTTPException(status_code=404, detail="未找到对应的抽签活动")
        if act.status == ActivityStatus.ARCHIVED or (act.is_demo and act.status != ActivityStatus.ACTIVE):
            current_active = db.scalar(
                select(Activity)
                .where(Activity.status == ActivityStatus.ACTIVE, Activity.id != act.id)
                .order_by(Activity.is_demo.asc(), Activity.id.desc())
            )
            if current_active:
                return current_active
            if act.status == ActivityStatus.ARCHIVED:
                raise HTTPException(status_code=404, detail="该抽签活动已归档")
        return act

    found = _find_default_open()
    if found:
        return found
    raise HTTPException(status_code=404, detail="当前暂无可用抽签活动")


@router.get("/healthz")
def healthz(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "service": "dayumentor-backend"}


@router.get("/api/v1/public/activity")
def get_public_activity(slug: str | None = Query(default=None), db: Session = Depends(get_db)):
    act = _resolve_public_activity(db, slug)
    return _serialize_public_activity(act)


@router.get("/api/v1/public/fairness")
def get_public_fairness(slug: str | None = Query(default=None), db: Session = Depends(get_db)):
    act = _resolve_public_activity(db, slug)
    return _build_fairness_public_summary(db, act)


@router.get("/api/v1/public/activities")
def list_public_activities(db: Session = Depends(get_db)):
    acts = db.scalars(
        select(Activity)
        .where(Activity.status.notin_((ActivityStatus.ARCHIVED, ActivityStatus.DRAFT)))
        .order_by(Activity.id.desc())
    ).all()
    return [_serialize_public_activity(a) for a in acts]
