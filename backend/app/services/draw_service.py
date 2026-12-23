"""事务级抽签执行、签池生成、多抽名单锁定及统一补抽服务。"""
import hashlib
from decimal import Decimal
import secrets
import threading
from typing import Any, Iterable
import uuid

_SQLITE_WRITE_LOCK = threading.Lock()

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import ensure_utc, utcnow
from app.models.entities import (
    Activity,
    ActivityStatus,
    Direction,
    DrawRecord,
    DrawSource,
    Major,
    MajorDirection,
    Mentor,
    PoolTicket,
    PreAssignment,
    Student,
    StudentDirectionTask,
    TaskOverrideType,
    TicketStatus,
    TicketType,
)
from app.services.audit_service import log_audit
from app.services.lottery_engine import (
    LotteryError,
    MentorQuotaSpec,
    check_remaining_feasibility,
    generate_direction_pool,
    pick_ticket_for_student,
    select_extra_draw_students,
)


class BusinessError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def ensure_student_default_tasks(db: Session, student: Student) -> None:
    """按学生所属专业的方向配置补齐缺失的默认任务（不覆盖已有手动/随机多抽配置）。"""
    mds = db.scalars(
        select(MajorDirection).where(
            MajorDirection.activity_id == student.activity_id,
            MajorDirection.major_id == student.major_id,
        )
    ).all()
    existing = {
        t.direction_id: t
        for t in db.scalars(
            select(StudentDirectionTask).where(StudentDirectionTask.student_id == student.id)
        ).all()
    }
    for md in mds:
        if md.direction_id not in existing:
            db.add(
                StudentDirectionTask(
                    activity_id=student.activity_id,
                    student_id=student.id,
                    direction_id=md.direction_id,
                    required_count=md.default_draw_count,
                    override_type=TaskOverrideType.DEFAULT,
                    completed_count=0,
                )
            )
    db.flush()


def sync_student_tasks_on_major_change(db: Session, student: Student, new_major_id: int) -> None:
    """转专业时同步学生方向任务：存在旧方向已完成记录则拦截；清理 completed_count=0 的旧任务后重建默认任务。"""
    new_major = db.get(Major, new_major_id)
    if not new_major or new_major.activity_id != student.activity_id:
        raise BusinessError("目标专业不存在或不属于当前活动", 400)
    new_dir_ids = set(
        db.scalars(
            select(MajorDirection.direction_id).where(
                MajorDirection.activity_id == student.activity_id,
                MajorDirection.major_id == new_major_id,
            )
        ).all()
    )
    if new_major.extra_quota_count > 0 and new_major.extra_quota_direction_id:
        new_dir_ids.add(new_major.extra_quota_direction_id)

    old_tasks = db.scalars(
        select(StudentDirectionTask).where(
            StudentDirectionTask.activity_id == student.activity_id,
            StudentDirectionTask.student_id == student.id,
        )
    ).all()
    to_delete = [t for t in old_tasks if t.direction_id not in new_dir_ids]
    # 先全量校验，再执行删除，杜绝抛出异常后 session 中残留部分删除
    if any(t.completed_count > 0 for t in to_delete):
        raise BusinessError(
            f"学生 {student.student_no} 在原专业方向已有抽签记录，不可直接变更专业",
            400,
        )
    for t in to_delete:
        db.delete(t)
    student.major_id = new_major_id
    db.flush()
    ensure_student_default_tasks(db, student)


def sync_major_tasks(db: Session, major: Major) -> None:
    """当专业-方向配置变更且活动未锁定时，同步该专业所有学生的默认抽签任务。"""
    mds = db.scalars(
        select(MajorDirection).where(MajorDirection.major_id == major.id)
    ).all()
    md_map = {md.direction_id: md.default_draw_count for md in mds}
    students = db.scalars(select(Student).where(Student.major_id == major.id)).all()
    for st in students:
        existing = {
            t.direction_id: t
            for t in db.scalars(
                select(StudentDirectionTask).where(StudentDirectionTask.student_id == st.id)
            ).all()
        }
        # 新增或更新默认任务
        for did, def_cnt in md_map.items():
            if did not in existing:
                db.add(
                    StudentDirectionTask(
                        activity_id=major.activity_id,
                        student_id=st.id,
                        direction_id=did,
                        required_count=def_cnt,
                        override_type=TaskOverrideType.DEFAULT,
                        completed_count=0,
                    )
                )
            elif existing[did].override_type == TaskOverrideType.DEFAULT and existing[did].completed_count == 0:
                existing[did].required_count = def_cnt
        # 删除已取消且未抽签的任务
        for did, task in existing.items():
            if did not in md_map and task.completed_count == 0:
                db.delete(task)
    db.flush()


def invalidate_activity_pools(
    db: Session,
    activity_id: int,
    direction_ids: Iterable[int] | None = None,
) -> None:
    """名单或规则发生变更后，同步失效受影响方向的已生成签池与活动封存指纹。"""
    q = select(Direction).where(Direction.activity_id == activity_id)
    if direction_ids is not None:
        id_list = list({int(x) for x in direction_ids if x is not None})
        if not id_list:
            return
        q = q.where(Direction.id.in_(id_list))
    dirs = db.scalars(q).all()
    for d in dirs:
        d.pool_generated = False
        d.pool_commitment_hash = ""
    act = db.get(Activity, activity_id)
    if act:
        act.pool_commitment_hash = ""


def assign_major_extra_quota(
    db: Session,
    *,
    major_id: int,
    direction_id: int,
    extra_count: int,
    mode: str,
    manual_student_ids: list[int] | None,
    actor_id: int | None,
    actor_name: str,
    ip_address: str = "",
    extra_draw_per_student: int = 1,
) -> list[dict[str, Any]]:
    """为如土木工程等专业配置多抽学生名单（人数、每人增加次数、随机或管理员指定）。"""
    major = db.get(Major, major_id)
    if not major:
        raise BusinessError("专业不存在", 404)
    activity = db.get(Activity, major.activity_id)
    if not activity or activity.status in (ActivityStatus.ACTIVE, ActivityStatus.PAUSED, ActivityStatus.ENDED, ActivityStatus.ARCHIVED):
        raise BusinessError("活动已发布锁定，禁止修改多抽名单")
    if major.extra_quota_locked:
        raise BusinessError("该专业多抽名单已锁定，如需调整请先解锁")
    if extra_draw_per_student < 1 or extra_draw_per_student > 10:
        raise BusinessError("每名入选学生额外增加抽签次数必须在 1 ~ 10 之间")

    md = db.scalar(
        select(MajorDirection).where(
            MajorDirection.major_id == major.id,
            MajorDirection.direction_id == direction_id,
        )
    )
    if not md:
        raise BusinessError("该专业未配置所选导师方向")

    students = db.scalars(
        select(Student).where(Student.major_id == major.id, Student.is_active.is_(True)).order_by(Student.student_no)
    ).all()
    if extra_count < 0 or extra_count > len(students):
        raise BusinessError(f"多抽学生人数必须在 0 ~ {len(students)} 之间")

    student_map = {s.id: s for s in students}
    if mode == "MANUAL":
        picked = list(dict.fromkeys(manual_student_ids or []))
        if len(picked) != extra_count:
            raise BusinessError(f"手动指定人数（{len(picked)}）与配置的多抽人数（{extra_count}）不一致")
        if any(sid not in student_map for sid in picked):
            raise BusinessError("包含不属于该专业的学生 ID")
        override_kind = TaskOverrideType.ADMIN_MANUAL
    else:
        try:
            picked = select_extra_draw_students([s.id for s in students], extra_count)
        except LotteryError as exc:
            raise BusinessError(str(exc))
        override_kind = TaskOverrideType.RANDOM_EXTRA

    picked_set = set(picked)
    # 校验若学生已有先行定向备案，新的应抽次数不得小于已备案数量
    pre_rows = db.execute(
        select(PreAssignment.student_id, func.count(PreAssignment.id))
        .where(
            PreAssignment.activity_id == major.activity_id,
            PreAssignment.direction_id == direction_id,
        )
        .group_by(PreAssignment.student_id)
    ).all()
    pre_by_s = {sid: int(cnt) for sid, cnt in pre_rows}
    for st in students:
        new_req = md.default_draw_count + (extra_draw_per_student if st.id in picked_set else 0)
        if new_req < pre_by_s.get(st.id, 0):
            raise BusinessError(
                f"学生 {st.name}({st.student_no}) 在该方向已有 {pre_by_s[st.id]} 条先行定向备案，请先调整定向备案后再变更应抽次数"
            )

    for st in students:
        ensure_student_default_tasks(db, st)
        task = db.scalar(
            select(StudentDirectionTask).where(
                StudentDirectionTask.student_id == st.id,
                StudentDirectionTask.direction_id == direction_id,
            )
        )
        if not task:
            continue
        if st.id in picked_set:
            task.required_count = md.default_draw_count + extra_draw_per_student
            task.override_type = override_kind
        else:
            task.required_count = md.default_draw_count
            task.override_type = TaskOverrideType.DEFAULT

    major.extra_quota_count = extra_count
    major.extra_draw_per_student = extra_draw_per_student
    major.extra_quota_direction_id = direction_id
    major.extra_quota_mode = "MANUAL" if mode == "MANUAL" else "RANDOM"

    # 若该方向之前生成过签池，因需求变动标记需重新生成并清空活动封存指纹
    invalidate_activity_pools(db, major.activity_id, [direction_id])

    picked_info = [
        {"student_id": sid, "student_no": student_map[sid].student_no, "name": student_map[sid].name}
        for sid in picked
    ]
    log_audit(
        db,
        activity_id=major.activity_id,
        actor_type="ADMIN",
        actor_id=actor_id,
        actor_name=actor_name,
        action="EXTRA_QUOTA_ASSIGN",
        target_type="MAJOR",
        target_id=major.id,
        ip_address=ip_address,
        detail={
            "major_name": major.name,
            "direction_id": direction_id,
            "mode": mode,
            "extra_count": extra_count,
            "extra_draw_per_student": extra_draw_per_student,
            "picked": picked_info,
        },
    )
    db.flush()
    return picked_info


def _recompute_activity_commitment_hash(db: Session, activity: Activity) -> str:
    """根据所有启用方向的签池指纹汇总计算活动级 SHA-256 承诺指纹。"""
    directions = db.scalars(
        select(Direction)
        .where(Direction.activity_id == activity.id, Direction.is_enabled.is_(True))
        .order_by(Direction.sort_order, Direction.id)
    ).all()
    if not directions:
        activity.pool_commitment_hash = ""
        return ""
    if any(not d.pool_generated for d in directions):
        activity.pool_commitment_hash = ""
        return ""
    payload = "|".join(
        f"{d.code}:{d.total_required_tickets}:{d.pre_assigned_count}:{d.base_tickets_count}:{d.extra_tickets_count}:{d.pool_commitment_hash}"
        for d in directions
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest().upper()
    activity.pool_commitment_hash = digest
    return digest


def _compute_direction_commitment_hash(
    direction_code: str,
    ticket_rows: list[PoolTicket],
    mentor_code_map: dict[int, str],
    mentor_groups: dict[int, str] | None = None,
) -> str:
    """对方向内全部签（含先行备案签、保底签、额外签）及专业分组计算确定性 SHA-256 指纹。"""
    ordered = sorted(ticket_rows, key=lambda t: t.ticket_code)
    mg = mentor_groups or {}
    payload = "\n".join(
        f"{direction_code}|{t.ticket_code}|{mentor_code_map.get(t.mentor_id, '')}|{mg.get(t.mentor_id, '')}|{t.ticket_type.value}"
        for t in ordered
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest().upper()


def generate_pools_for_activity(
    db: Session,
    *,
    activity_id: int,
    direction_id: int | None = None,
    actor_id: int | None = None,
    actor_name: str = "system",
    ip_address: str = "",
) -> list[dict[str, Any]]:
    """为活动下指定方向或全部启用方向生成签池（含先行定向备案扣减及 SHA-256 承诺指纹；锁定后拒绝重新生成）。"""
    activity = db.get(Activity, activity_id)
    if not activity:
        raise BusinessError("活动不存在", 404)
    if activity.status in (ActivityStatus.ACTIVE, ActivityStatus.PAUSED, ActivityStatus.ENDED, ActivityStatus.ARCHIVED):
        raise BusinessError("活动已正式发布并锁定，禁止重新生成签池")

    q = select(Direction).where(Direction.activity_id == activity_id, Direction.is_enabled.is_(True))
    if direction_id is not None:
        q = q.where(Direction.id == direction_id)
    directions = db.scalars(q.order_by(Direction.sort_order, Direction.id)).all()
    if not directions:
        raise BusinessError("未找到可生成签池的导师方向", 404)

    results: list[dict[str, Any]] = []
    now = utcnow()
    affected_student_ids: set[int] = set()

    for d in directions:
        # 仅拦截已产生正式在线/补抽记录的方向（PRE_ASSIGNED 随签池重建）
        existing_live_draws = db.scalar(
            select(func.count(DrawRecord.id)).where(
                DrawRecord.activity_id == activity_id,
                DrawRecord.direction_id == d.id,
                DrawRecord.source != DrawSource.PRE_ASSIGNED,
            )
        ) or 0
        if existing_live_draws > 0:
            raise BusinessError(f"方向「{d.name}」已产生 {existing_live_draws} 条正式抽签记录，禁止重新生成签池")

        mentors = db.scalars(
            select(Mentor).where(
                Mentor.activity_id == activity_id,
                Mentor.direction_id == d.id,
                Mentor.is_participating.is_(True),
            ).order_by(Mentor.id)
        ).all()
        mentor_map = {m.id: m for m in mentors}
        mentor_code_map = {m.id: m.mentor_code for m in mentors}
        mentor_groups = {m.id: (m.sub_group or "").strip() for m in mentors}

        # 读取启用学生在该方向的任务需求
        task_objs = db.scalars(
            select(StudentDirectionTask)
            .join(Student, Student.id == StudentDirectionTask.student_id)
            .where(
                StudentDirectionTask.activity_id == activity_id,
                StudentDirectionTask.direction_id == d.id,
                Student.is_active.is_(True),
            )
        ).all()
        task_map = {t.student_id: t for t in task_objs}
        student_objs = {
            s.id: s
            for s in (
                db.scalars(select(Student).where(Student.id.in_(list(task_map.keys())))).all()
                if task_map else []
            )
        }

        # 读取本方向先行定向备案记录并校验
        pre_list = db.scalars(
            select(PreAssignment)
            .where(PreAssignment.activity_id == activity_id, PreAssignment.direction_id == d.id)
            .order_by(PreAssignment.id)
        ).all()

        pre_by_mentor: dict[int, int] = {}
        pre_by_student: dict[int, int] = {}
        pre_groups_by_student: dict[int, set[str]] = {}
        pre_pairs: set[tuple[int, int]] = set()
        for pa in pre_list:
            st = student_objs.get(pa.student_id)
            mt = mentor_map.get(pa.mentor_id)
            tk = task_map.get(pa.student_id)
            if not st or not tk or tk.required_count <= 0:
                raise BusinessError(f"方向「{d.name}」存在无效先行备案（学生ID={pa.student_id} 未启用或无本方向任务）")
            if not mt:
                raise BusinessError(f"方向「{d.name}」存在无效先行备案（导师ID={pa.mentor_id} 未参与或不在本方向）")
            if d.enforce_group_mutex:
                g = mentor_groups.get(mt.id, "")
                if g:
                    used_g = pre_groups_by_student.setdefault(pa.student_id, set())
                    if g in used_g:
                        raise BusinessError(f"学生 {st.name}({st.student_no}) 在「{d.name}」存在同专业分组（{g}组）的重复先行备案")
                    used_g.add(g)
            pre_by_student[pa.student_id] = pre_by_student.get(pa.student_id, 0) + 1
            pre_by_mentor[pa.mentor_id] = pre_by_mentor.get(pa.mentor_id, 0) + 1
            if pre_by_student[pa.student_id] > tk.required_count:
                raise BusinessError(f"学生 {st.name}({st.student_no}) 在「{d.name}」的先行备案次数超过应抽次数 {tk.required_count}")
            if pre_by_mentor[pa.mentor_id] > mt.max_students:
                raise BusinessError(f"导师 {mt.name}({mt.mentor_code}) 的先行备案人数超过最高指导上限 {mt.max_students}")
            pre_pairs.add((pa.student_id, pa.mentor_id))

        # 计算总需求与扣除备案后的随机签池需求
        total_req = sum(t.required_count for t in task_objs if t.required_count > 0)
        s_rem = {
            sid: t.required_count - pre_by_student.get(sid, 0)
            for sid, t in task_map.items()
            if t.required_count - pre_by_student.get(sid, 0) > 0
        }
        random_req = sum(s_rem.values())

        # 先验证有效签池可生成且无死锁，再清理旧数据
        eff_specs = []
        for m in mentors:
            used = pre_by_mentor.get(m.id, 0)
            eff_min = max(0, m.min_students - used)
            eff_max = m.max_students - used
            eff_specs.append(MentorQuotaSpec(m.id, eff_min, eff_max, Decimal(str(m.weight))))

        try:
            pool_res = generate_direction_pool(
                eff_specs,
                random_req,
                enforce_group_mutex=d.enforce_group_mutex,
                mentor_groups=mentor_groups,
                student_rem=s_rem,
                drawn_pairs=pre_pairs,
            )
        except LotteryError as exc:
            raise BusinessError(f"方向「{d.name}」签池生成失败（已扣除 {len(pre_list)} 组先行备案）：{exc}")

        if random_req > 0 and not check_remaining_feasibility(
            s_rem,
            pool_res.mentor_allocations,
            pre_pairs,
            enforce_group_mutex=d.enforce_group_mutex,
            mentor_groups=mentor_groups,
        ):
            raise BusinessError(f"方向「{d.name}」分配约束不可行（扣除先行备案及专业分组互斥后存在潜在死锁），请检查导师上下限及分组配置")

        # 清理旧的 PRE_ASSIGNED 记录、旧签池并重置该方向任务进度
        db.execute(
            delete(DrawRecord).where(
                DrawRecord.activity_id == activity_id,
                DrawRecord.direction_id == d.id,
                DrawRecord.source == DrawSource.PRE_ASSIGNED,
            )
        )
        db.flush()
        db.execute(delete(PoolTicket).where(PoolTicket.activity_id == activity_id, PoolTicket.direction_id == d.id))
        db.flush()

        for t in task_objs:
            t.completed_count = 0
            affected_student_ids.add(t.student_id)
        for sid in affected_student_ids:
            st = student_objs.get(sid)
            if st:
                st.completed_all_at = None

        all_ticket_rows: list[PoolTicket] = []

        # 1. 为先行定向备案写入专属 PRE_ASSIGNED 签（状态 DRAWN）及正式 DrawRecord
        student_seq: dict[int, int] = {}
        for idx, pa in enumerate(pre_list, start=1):
            st = student_objs[pa.student_id]
            tk = task_map[pa.student_id]
            seq = student_seq.get(pa.student_id, 0) + 1
            student_seq[pa.student_id] = seq

            pre_ticket = PoolTicket(
                activity_id=activity_id,
                direction_id=d.id,
                mentor_id=pa.mentor_id,
                ticket_code=f"{d.code}-PRE-{idx:04d}-{secrets.token_hex(3).upper()}",
                ticket_type=TicketType.PRE_ASSIGNED,
                status=TicketStatus.DRAWN,
                drawn_by_student_id=pa.student_id,
                drawn_at=pa.created_at,
            )
            db.add(pre_ticket)
            db.flush()
            all_ticket_rows.append(pre_ticket)

            db.add(
                DrawRecord(
                    activity_id=activity_id,
                    student_id=pa.student_id,
                    major_id=st.major_id,
                    direction_id=d.id,
                    mentor_id=pa.mentor_id,
                    ticket_id=pre_ticket.id,
                    draw_seq=seq,
                    source=DrawSource.PRE_ASSIGNED,
                    remark=(pa.remark or "")[:255],
                    idempotency_key=f"pre-assign-{pa.id}",
                    request_id=f"pre-{pa.id}-{uuid.uuid4().hex[:10]}",
                    created_at=pa.created_at,
                )
            )
            tk.completed_count = seq

        # 2. 打乱随机签顺序避免暴露导师顺序规律，写入 AVAILABLE 状态签
        shuffled_tickets = list(pool_res.tickets)
        for i in range(len(shuffled_tickets) - 1, 0, -1):
            j = secrets.randbelow(i + 1)
            shuffled_tickets[i], shuffled_tickets[j] = shuffled_tickets[j], shuffled_tickets[i]

        rand_ticket_rows = [
            PoolTicket(
                activity_id=activity_id,
                direction_id=d.id,
                mentor_id=tk.mentor_id,
                ticket_code=f"{d.code}-{i + 1:04d}-{secrets.token_hex(3).upper()}",
                ticket_type=TicketType.BASE if tk.ticket_type == "BASE" else TicketType.EXTRA,
                status=TicketStatus.AVAILABLE,
            )
            for i, tk in enumerate(shuffled_tickets)
        ]
        db.add_all(rand_ticket_rows)
        db.flush()
        all_ticket_rows.extend(rand_ticket_rows)

        for m in mentors:
            used = pre_by_mentor.get(m.id, 0)
            m.allocated_tickets = used + pool_res.mentor_allocations.get(m.id, 0)
            m.drawn_count = used

        dir_hash = _compute_direction_commitment_hash(d.code, all_ticket_rows, mentor_code_map, mentor_groups)

        d.pool_generated = True
        d.total_required_tickets = total_req
        d.pre_assigned_count = len(pre_list)
        d.min_capacity_sum = sum(m.min_students for m in mentors)
        d.max_capacity_sum = sum(m.max_students for m in mentors)
        d.base_tickets_count = pool_res.base_count
        d.extra_tickets_count = pool_res.extra_count
        d.drawn_tickets_count = len(pre_list)
        d.remaining_tickets_count = pool_res.total_required
        d.pool_commitment_hash = dir_hash
        d.pool_generated_at = now

        results.append({
            "direction_id": d.id,
            "direction_name": d.name,
            "mentor_count": len(mentors),
            "total": total_req,
            "pre_assigned": len(pre_list),
            "base": pool_res.base_count,
            "extra": pool_res.extra_count,
            "min_sum": d.min_capacity_sum,
            "max_sum": d.max_capacity_sum,
            "commitment_hash": dir_hash,
        })

    # 若某些学生已因先行备案完成全部任务，更新 completed_all_at
    if affected_student_ids:
        all_aff_tasks = db.scalars(
            select(StudentDirectionTask).where(StudentDirectionTask.student_id.in_(list(affected_student_ids)))
        ).all()
        by_sid: dict[int, list[StudentDirectionTask]] = {}
        for t in all_aff_tasks:
            by_sid.setdefault(t.student_id, []).append(t)
        for sid, s_tasks in by_sid.items():
            if s_tasks and all(t.completed_count >= t.required_count for t in s_tasks):
                st = db.get(Student, sid)
                if st:
                    st.completed_all_at = now

    act_hash = _recompute_activity_commitment_hash(db, activity)

    log_audit(
        db,
        activity_id=activity_id,
        actor_type="ADMIN",
        actor_id=actor_id,
        actor_name=actor_name,
        action="POOL_GENERATE",
        target_type="ACTIVITY",
        target_id=activity_id,
        ip_address=ip_address,
        detail={"directions": results, "activity_commitment_hash": act_hash},
    )
    db.flush()
    return results


def create_pre_assignment(
    db: Session,
    *,
    activity_id: int,
    student_id: int,
    mentor_id: int,
    remark: str,
    actor_id: int | None,
    actor_name: str,
    request_id: str = "",
    ip_address: str = "",
) -> dict[str, Any]:
    """根据最终确认业务规则，严禁管理员指定具体导师。"""
    raise BusinessError(
        "根据学院最终确认规则，系统仅支持配置获得额外抽签次数的学生资格，不允许指定具体指导教师",
        403,
    )


def delete_pre_assignment(
    db: Session,
    *,
    pre_assignment_id: int,
    actor_id: int | None,
    actor_name: str,
    request_id: str = "",
    ip_address: str = "",
) -> dict[str, Any]:
    """在活动发布锁定前撤销一条先行定向备案并同步签池。"""
    pa = db.get(PreAssignment, pre_assignment_id)
    if not pa:
        raise BusinessError("定向备案记录不存在", 404)
    activity = db.get(Activity, pa.activity_id)
    if not activity:
        raise BusinessError("活动不存在", 404)
    if activity.status in (ActivityStatus.ACTIVE, ActivityStatus.PAUSED, ActivityStatus.ENDED, ActivityStatus.ARCHIVED):
        raise BusinessError("活动已正式发布锁定，严禁撤销定向备案")

    direction = db.get(Direction, pa.direction_id)
    student = db.get(Student, pa.student_id)
    mentor = db.get(Mentor, pa.mentor_id)
    was_generated = bool(direction and direction.pool_generated)

    log_audit(
        db,
        activity_id=pa.activity_id,
        actor_type="ADMIN",
        actor_id=actor_id,
        actor_name=actor_name,
        action="PRE_ASSIGN_DELETE",
        target_type="PRE_ASSIGNMENT",
        target_id=pa.id,
        request_id=request_id,
        ip_address=ip_address,
        detail={
            "direction_name": direction.name if direction else "",
            "student_no": student.student_no if student else "",
            "student_name": student.name if student else "",
            "mentor_code": mentor.mentor_code if mentor else "",
            "mentor_name": mentor.name if mentor else "",
            "remark": pa.remark,
        },
    )
    did = pa.direction_id
    aid = pa.activity_id
    db.delete(pa)
    db.flush()

    if direction:
        if was_generated:
            generate_pools_for_activity(
                db,
                activity_id=aid,
                direction_id=did,
                actor_id=actor_id,
                actor_name=actor_name,
                ip_address=ip_address,
            )
        else:
            db.execute(
                delete(DrawRecord).where(
                    DrawRecord.activity_id == aid,
                    DrawRecord.direction_id == did,
                    DrawRecord.source == DrawSource.PRE_ASSIGNED,
                )
            )
            direction.pool_generated = False
            activity.pool_commitment_hash = ""
    db.flush()
    return {"message": "定向备案已撤销", "direction_id": did}


def _format_draw_result(
    db: Session,
    rec: DrawRecord,
    direction: Direction,
    mentor: Mentor,
    task: StudentDirectionTask,
    idempotent_replay: bool = False,
) -> dict[str, Any]:
    student = db.get(Student, rec.student_id)
    ticket = db.get(PoolTicket, rec.ticket_id)
    all_tasks = db.scalars(
        select(StudentDirectionTask).where(StudentDirectionTask.student_id == rec.student_id)
    ).all()
    total_required = sum(t.required_count for t in all_tasks)
    total_completed = sum(t.completed_count for t in all_tasks)
    return {
        "record_id": rec.id,
        "request_id": rec.request_id,
        "ticket_code": ticket.ticket_code if ticket else "",
        "idempotency_key": rec.idempotency_key,
        "idempotent_replay": idempotent_replay,
        "direction_id": direction.id,
        "direction_name": direction.name,
        "draw_seq": rec.draw_seq,
        "direction_required_count": task.required_count,
        "direction_completed_count": task.completed_count,
        "direction_remaining_count": task.required_count - task.completed_count,
        "mentor_code": mentor.mentor_code,
        "mentor_name": mentor.name,
        "mentor_college": mentor.college,
        "mentor_title": mentor.title,
        "mentor_sub_group": mentor.sub_group or "",
        "source": rec.source.value,
        "remark": rec.remark,
        "drawn_at": rec.created_at.isoformat(),
        "total_required": total_required,
        "total_completed": total_completed,
        "all_completed": bool(student and student.completed_all_at) or (total_completed >= total_required),
    }


def _is_makeup_time_eligible(activity: Activity, now=None) -> bool:
    """统一随机补抽仅允许在活动已结束（ENDED）或已过截止时间后执行（B3）。"""
    if activity.status == ActivityStatus.ENDED:
        return True
    if activity.status in (ActivityStatus.ACTIVE, ActivityStatus.PAUSED) and activity.end_at is not None:
        return (now or utcnow()) > ensure_utc(activity.end_at)
    return False


def get_makeup_draw_preview(db: Session, activity_id: int) -> dict[str, Any]:
    """查询统一随机补抽的可用性与待补抽人数/签数预览（B3）。"""
    activity = db.get(Activity, activity_id)
    if not activity:
        raise BusinessError("活动不存在", 404)
    rows = db.execute(
        select(
            StudentDirectionTask.student_id,
            StudentDirectionTask.required_count - StudentDirectionTask.completed_count,
        )
        .join(Student, Student.id == StudentDirectionTask.student_id)
        .where(
            StudentDirectionTask.activity_id == activity_id,
            Student.is_active.is_(True),
            StudentDirectionTask.completed_count < StudentDirectionTask.required_count,
        )
    ).all()
    pending_students = len({r[0] for r in rows if r[1] > 0})
    pending_draws = sum(int(r[1]) for r in rows if r[1] > 0)
    time_eligible = _is_makeup_time_eligible(activity)
    can_execute = bool(time_eligible and pending_draws > 0)
    if not time_eligible:
        reason = "统一随机补抽仅允许在活动已结束（ENDED）或已过截止时间后执行"
    elif pending_draws == 0:
        reason = "当前所有启用学生均已完成抽签，无需补抽"
    else:
        reason = "满足截止后统一随机补抽条件"
    return {
        "activity_id": activity_id,
        "status": activity.status.value,
        "end_at": activity.end_at.isoformat() if activity.end_at else None,
        "time_eligible": time_eligible,
        "can_execute": can_execute,
        "reason": reason,
        "pending_students": pending_students,
        "pending_draws": pending_draws,
    }


def _execute_draw_in_current_tx(
    db: Session,
    *,
    student_id: int,
    direction_id: int,
    idempotency_key: str,
    source: DrawSource,
    actor_type: str,
    actor_id: int | None,
    actor_name: str,
    request_id: str,
    client_ip: str = "",
    user_agent: str = "",
    ignore_time_window: bool = False,
    expected_seq: int | None = None,
) -> dict[str, Any]:
    """在当前数据库事务内执行一次原子抽签。调用方须负责 commit / rollback。"""
    student = db.get(Student, student_id)
    if not student or not student.is_active:
        raise BusinessError("学生账号不存在或已停用", 403)

    # 1. 幂等快速回放（拦截同键跨方向串用）
    existing = db.scalar(
        select(DrawRecord).where(
            DrawRecord.activity_id == student.activity_id,
            DrawRecord.student_id == student.id,
            DrawRecord.idempotency_key == idempotency_key,
        )
    )
    if existing:
        if existing.direction_id != direction_id:
            raise BusinessError("幂等请求编号已用于其他方向，请刷新页面重试", 409)
        direction = db.get(Direction, existing.direction_id)
        mentor = db.get(Mentor, existing.mentor_id)
        task = db.scalar(
            select(StudentDirectionTask).where(
                StudentDirectionTask.student_id == student.id,
                StudentDirectionTask.direction_id == existing.direction_id,
            )
        )
        assert direction and mentor and task
        return _format_draw_result(db, existing, direction, mentor, task, idempotent_replay=True)

    # 2. 校验活动状态与起止时间
    activity = db.get(Activity, student.activity_id)
    if not activity:
        raise BusinessError("抽签活动不存在", 404)

    if source == DrawSource.STUDENT_ONLINE:
        if activity.status == ActivityStatus.PAUSED:
            raise BusinessError("活动当前已暂停，请等待教务管理员恢复后再试", 403)
        if activity.status != ActivityStatus.ACTIVE:
            raise BusinessError("当前活动未处于开放抽签状态", 403)
        now = utcnow()
        if not ignore_time_window:
            start_at = ensure_utc(activity.start_at)
            end_at = ensure_utc(activity.end_at)
            if start_at and now < start_at:
                raise BusinessError("抽签尚未开始，请在规定时间内参与", 403)
            if end_at and now > end_at:
                raise BusinessError("本次抽签已过截止时间", 403)
    else:
        # 管理员补抽仅允许在已结束（ENDED）或已过截止时间后执行（B3）
        if not _is_makeup_time_eligible(activity):
            raise BusinessError("统一随机补抽仅允许在活动已结束（ENDED）或已过截止时间后执行", 400)

    # 3. 固定无环锁顺序，在任何写入与 flush 前一次性加行级排他更新锁：
    #    Student -> Direction -> StudentDirectionTask
    #    PostgreSQL 下使用 FOR NO KEY UPDATE（SQLAlchemy key_share=True），
    #    既串行化同生跨方向并发与同方向库存变更，又与外键 FOR KEY SHARE 兼容，根除锁升级死锁；
    #    SQLite 下通过进程内 _SQLITE_WRITE_LOCK 串行化写事务。
    bind = db.get_bind()
    is_pg = bind.dialect.name == "postgresql"
    if is_pg:
        locked_student = db.scalar(
            select(Student).where(Student.id == student.id).with_for_update(key_share=True)
        )
        if not locked_student or not locked_student.is_active:
            raise BusinessError("学生账号不存在或已停用", 403)
        student = locked_student

    dir_stmt = select(Direction).where(
        Direction.id == direction_id,
        Direction.activity_id == activity.id,
    )
    if is_pg:
        dir_stmt = dir_stmt.with_for_update(key_share=True)
    direction = db.scalar(dir_stmt)
    if not direction or not direction.is_enabled:
        raise BusinessError("导师方向不存在或未启用", 404)
    if not direction.pool_generated:
        raise BusinessError("该方向签池尚未生成，请联系教务管理员", 400)

    task_stmt = select(StudentDirectionTask).where(
        StudentDirectionTask.activity_id == activity.id,
        StudentDirectionTask.student_id == student.id,
        StudentDirectionTask.direction_id == direction.id,
    )
    if is_pg:
        task_stmt = task_stmt.with_for_update(key_share=True)
    task = db.scalar(task_stmt)
    if not task or task.required_count <= 0:
        raise BusinessError("您无需参与该方向的抽签任务", 403)

    # 锁内重读活动状态与时间窗，消除暂停/结束与排队请求间的竞态窗口
    db.refresh(activity)
    if source == DrawSource.STUDENT_ONLINE:
        if activity.status == ActivityStatus.PAUSED:
            raise BusinessError("活动当前已暂停，请等待教务管理员恢复后再试", 403)
        if activity.status != ActivityStatus.ACTIVE:
            raise BusinessError("当前活动未处于开放抽签状态", 403)
        if not ignore_time_window:
            now_locked = utcnow()
            start_at = ensure_utc(activity.start_at)
            end_at = ensure_utc(activity.end_at)
            if start_at and now_locked < start_at:
                raise BusinessError("抽签尚未开始，请在规定时间内参与", 403)
            if end_at and now_locked > end_at:
                raise BusinessError("本次抽签已过截止时间", 403)
    else:
        if not _is_makeup_time_eligible(activity):
            raise BusinessError("统一随机补抽仅允许在活动已结束（ENDED）或已过截止时间后执行", 400)

    # 锁后再查一次幂等键（防止同学生并发同 key 穿透，并拦截跨方向串用）
    existing = db.scalar(
        select(DrawRecord).where(
            DrawRecord.activity_id == activity.id,
            DrawRecord.student_id == student.id,
            DrawRecord.idempotency_key == idempotency_key,
        )
    )
    if existing:
        if existing.direction_id != direction_id:
            raise BusinessError("幂等请求编号已用于其他方向，请刷新页面重试", 409)
        mentor = db.get(Mentor, existing.mentor_id)
        assert mentor
        return _format_draw_result(db, existing, direction, mentor, task, idempotent_replay=True)

    # 4. 校验剩余次数、可选预期序号与库存
    if task.completed_count >= task.required_count:
        raise BusinessError("您已完成本方向的全部抽签任务，不可重复抽取", 409)
    if expected_seq is not None and task.completed_count + 1 != expected_seq:
        raise BusinessError("检测到其他页面或设备已提交本次抽签，请刷新查看最新结果", 409)
    if direction.remaining_tickets_count <= 0:
        raise BusinessError("当前方向签池已无剩余名额，请联系管理员", 409)

    # 5. 查询当前可用签与防死锁状态
    available_rows = db.execute(
        select(PoolTicket.id, PoolTicket.mentor_id).where(
            PoolTicket.activity_id == activity.id,
            PoolTicket.direction_id == direction.id,
            PoolTicket.status == TicketStatus.AVAILABLE,
        )
    ).all()
    if not available_rows:
        raise BusinessError("当前方向签池库存已空", 409)

    # 构造该方向剩余未完成学生与导师库存（用于必要时的 Dinic 可行性检查）
    mentor_rem: dict[int, int] = {}
    for _, mid in available_rows:
        mentor_rem[mid] = mentor_rem.get(mid, 0) + 1

    # 仅加载当前学生在本方向及同活动下已抽中的导师，确保同一学生绝不重复抽中同一导师
    student_existing_mentors = set(
        db.scalars(
            select(DrawRecord.mentor_id).where(
                DrawRecord.activity_id == activity.id,
                DrawRecord.student_id == student.id,
            )
        ).all()
    )

    # 查询是否存在同一学生同方向多抽且某导师剩余>=2张的复杂情况
    remaining_tasks = db.execute(
        select(StudentDirectionTask.student_id, StudentDirectionTask.required_count - StudentDirectionTask.completed_count)
        .join(Student, Student.id == StudentDirectionTask.student_id)
        .where(
            StudentDirectionTask.activity_id == activity.id,
            StudentDirectionTask.direction_id == direction.id,
            Student.is_active.is_(True),
            StudentDirectionTask.completed_count < StudentDirectionTask.required_count,
        )
    ).all()
    student_rem = {sid: rem for sid, rem in remaining_tasks if rem > 0}
    has_complex = any(rem > 1 for rem in student_rem.values()) and any(c > 1 for c in mentor_rem.values())

    mentor_groups: dict[int, str] | None = None
    if direction.enforce_group_mutex:
        mg_rows = db.execute(
            select(Mentor.id, Mentor.sub_group).where(
                Mentor.activity_id == activity.id,
                Mentor.direction_id == direction.id,
            )
        ).all()
        mentor_groups = {mid: (sg or "").strip() for mid, sg in mg_rows}

    drawn_pairs: set[tuple[int, int]] = {(student.id, mid) for mid in student_existing_mentors}
    # 无条件补齐当前方向与活跃剩余学生相关的已分配冲突边
    # 注意：开启 enforce_group_mutex 时，即使已抽导师 m_i 余签为 0，其所属分组对该生依然构成互斥冲突！
    pair_rows = db.execute(
        select(DrawRecord.student_id, DrawRecord.mentor_id).where(
            DrawRecord.activity_id == activity.id,
            DrawRecord.direction_id == direction.id,
        )
    ).all()
    for s_i, m_i in pair_rows:
        if s_i in student_rem and (direction.enforce_group_mutex or m_i in mentor_rem):
            drawn_pairs.add((s_i, m_i))

    try:
        chosen_ticket_id, chosen_mentor_id = pick_ticket_for_student(
            student_id=student.id,
            available_tickets=[(r[0], r[1]) for r in available_rows],
            student_rem=student_rem,
            mentor_rem=mentor_rem,
            drawn_pairs=drawn_pairs,
            enforce_group_mutex=direction.enforce_group_mutex,
            mentor_groups=mentor_groups,
        )
    except LotteryError as exc:
        raise BusinessError(str(exc), 409)

    now = utcnow()
    ticket = db.get(PoolTicket, chosen_ticket_id)
    mentor = db.get(Mentor, chosen_mentor_id)
    if not ticket or ticket.status != TicketStatus.AVAILABLE or not mentor:
        raise BusinessError("签池状态异常，请重试", 409)

    # 6. 原子写入与扣减
    ticket.status = TicketStatus.DRAWN
    ticket.drawn_by_student_id = student.id
    ticket.drawn_at = now

    mentor.drawn_count += 1
    direction.drawn_tickets_count += 1
    direction.remaining_tickets_count -= 1
    task.completed_count += 1
    draw_seq = task.completed_count

    rec = DrawRecord(
        activity_id=activity.id,
        student_id=student.id,
        major_id=student.major_id,
        direction_id=direction.id,
        mentor_id=mentor.id,
        ticket_id=ticket.id,
        draw_seq=draw_seq,
        source=source,
        idempotency_key=idempotency_key,
        request_id=request_id,
        client_ip=(client_ip or "")[:64],
        user_agent=(user_agent or "")[:255],
        created_at=now,
    )
    db.add(rec)
    db.flush()

    # 7. 更新学生全部完成时间（步骤 3.1 已前置持有 Student 行 FOR NO KEY UPDATE 锁，同生跨方向并发已串行）
    all_tasks = db.scalars(
        select(StudentDirectionTask).where(StudentDirectionTask.student_id == student.id)
    ).all()
    if all_tasks and all(t.completed_count >= t.required_count for t in all_tasks):
        student.completed_all_at = now

    # 8. 写入审计日志
    log_audit(
        db,
        activity_id=activity.id,
        actor_type=actor_type,
        actor_id=actor_id,
        actor_name=actor_name,
        action="LOTTERY_DRAW" if source == DrawSource.STUDENT_ONLINE else "LOTTERY_MAKEUP_DRAW",
        target_type="DRAW_RECORD",
        target_id=rec.id,
        request_id=request_id,
        ip_address=client_ip,
        detail={
            "student_no": student.student_no,
            "student_name": student.name,
            "direction_name": direction.name,
            "mentor_code": mentor.mentor_code,
            "mentor_name": mentor.name,
            "draw_seq": draw_seq,
            "ticket_code": ticket.ticket_code,
            "source": source.value,
            "idempotency_key": idempotency_key,
        },
    )
    db.flush()
    return _format_draw_result(db, rec, direction, mentor, task, idempotent_replay=False)


def perform_student_draw(
    db: Session,
    *,
    student_id: int,
    direction_id: int,
    idempotency_key: str,
    request_id: str,
    client_ip: str = "",
    user_agent: str = "",
    expected_seq: int | None = None,
) -> dict[str, Any]:
    key = (idempotency_key or "").strip()
    if not key or len(key) < 6 or len(key) > 128:
        raise BusinessError("缺少有效的幂等请求编号 idempotency_key", 400)
    is_sqlite = db.get_bind().dialect.name == "sqlite"
    try:
        if is_sqlite:
            with _SQLITE_WRITE_LOCK:
                result = _execute_draw_in_current_tx(
                    db,
                    student_id=student_id,
                    direction_id=direction_id,
                    idempotency_key=key,
                    source=DrawSource.STUDENT_ONLINE,
                    actor_type="STUDENT",
                    actor_id=student_id,
                    actor_name=str(student_id),
                    request_id=request_id,
                    client_ip=client_ip,
                    user_agent=user_agent,
                    expected_seq=expected_seq,
                )
                db.commit()
                return result
        result = _execute_draw_in_current_tx(
            db,
            student_id=student_id,
            direction_id=direction_id,
            idempotency_key=key,
            source=DrawSource.STUDENT_ONLINE,
            actor_type="STUDENT",
            actor_id=student_id,
            actor_name=str(student_id),
            request_id=request_id,
            client_ip=client_ip,
            user_agent=user_agent,
            expected_seq=expected_seq,
        )
        db.commit()
        return result
    except IntegrityError:
        db.rollback()
        # 若并发触发相同 idempotency_key 唯一约束，重新查询并返回幂等结果（拦截跨方向串用）
        student = db.get(Student, student_id)
        if student:
            existing = db.scalar(
                select(DrawRecord).where(
                    DrawRecord.activity_id == student.activity_id,
                    DrawRecord.student_id == student.id,
                    DrawRecord.idempotency_key == key,
                )
            )
            if existing:
                if existing.direction_id != direction_id:
                    raise BusinessError("幂等请求编号已用于其他方向，请刷新页面重试", 409)
                direction = db.get(Direction, existing.direction_id)
                mentor = db.get(Mentor, existing.mentor_id)
                task = db.scalar(
                    select(StudentDirectionTask).where(
                        StudentDirectionTask.student_id == student.id,
                        StudentDirectionTask.direction_id == existing.direction_id,
                    )
                )
                if direction and mentor and task:
                    return _format_draw_result(db, existing, direction, mentor, task, idempotent_replay=True)
        raise BusinessError("并发抽签冲突，请刷新页面查看结果后重试", 409)
    except BusinessError:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


def perform_admin_makeup_draw(
    db: Session,
    *,
    activity_id: int,
    admin_id: int | None,
    admin_name: str,
    ip_address: str = "",
) -> dict[str, Any]:
    """管理员对所有尚未完成抽签的学生统一执行随机补抽（沿用同一签池与算法，记录来源 ADMIN_MAKEUP）。"""
    activity = db.get(Activity, activity_id)
    if not activity:
        raise BusinessError("活动不存在", 404)
    if not _is_makeup_time_eligible(activity):
        raise BusinessError("统一随机补抽仅允许在活动已结束（ENDED）或已过截止时间后执行", 400)

    pending_tasks = db.execute(
        select(StudentDirectionTask.student_id, StudentDirectionTask.direction_id, StudentDirectionTask.required_count - StudentDirectionTask.completed_count)
        .join(Student, Student.id == StudentDirectionTask.student_id)
        .where(
            StudentDirectionTask.activity_id == activity_id,
            Student.is_active.is_(True),
            StudentDirectionTask.completed_count < StudentDirectionTask.required_count,
        )
        .order_by(StudentDirectionTask.direction_id, StudentDirectionTask.student_id)
    ).all()

    total_drawn = 0
    errors: list[str] = []
    drawn_items: list[dict[str, Any]] = []

    for sid, did, rem in pending_tasks:
        for seq_i in range(rem):
            req_id = f"makeup-{uuid.uuid4().hex[:16]}"
            idem_key = f"makeup-{activity_id}-{sid}-{did}-{uuid.uuid4().hex[:12]}"
            try:
                res = _execute_draw_in_current_tx(
                    db,
                    student_id=sid,
                    direction_id=did,
                    idempotency_key=idem_key,
                    source=DrawSource.ADMIN_MAKEUP,
                    actor_type="ADMIN",
                    actor_id=admin_id,
                    actor_name=admin_name,
                    request_id=req_id,
                    client_ip=ip_address,
                    ignore_time_window=True,
                )
                db.commit()
                total_drawn += 1
                drawn_items.append(res)
            except BusinessError as exc:
                db.rollback()
                errors.append(f"学生ID={sid}, 方向ID={did}, 第{seq_i + 1}次: {exc.message}")

    log_audit(
        db,
        activity_id=activity_id,
        actor_type="ADMIN",
        actor_id=admin_id,
        actor_name=admin_name,
        action="MAKEUP_DRAW_BATCH",
        target_type="ACTIVITY",
        target_id=activity_id,
        ip_address=ip_address,
        detail={"drawn_count": total_drawn, "error_count": len(errors), "errors": errors[:20]},
    )
    db.commit()
    return {
        "activity_id": activity_id,
        "drawn_count": total_drawn,
        "error_count": len(errors),
        "errors": errors[:50],
        "records_preview": drawn_items[:50],
    }
