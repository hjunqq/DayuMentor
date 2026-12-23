"""发布前 7 项完整性与分配约束自动预检查服务。"""
from collections import Counter
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import (
    Activity,
    Direction,
    Major,
    MajorDirection,
    Mentor,
    PreAssignment,
    Student,
    StudentDirectionTask,
)
from app.services.lottery_engine import MentorQuotaSpec, check_remaining_feasibility, generate_direction_pool, LotteryError


def run_activity_precheck(db: Session, activity_id: int) -> dict[str, Any]:
    activity = db.get(Activity, activity_id)
    if not activity:
        raise ValueError("活动不存在")

    checks: list[dict[str, Any]] = []

    majors = db.scalars(select(Major).where(Major.activity_id == activity_id, Major.is_enabled.is_(True))).all()
    directions = db.scalars(select(Direction).where(Direction.activity_id == activity_id, Direction.is_enabled.is_(True))).all()
    students = db.scalars(select(Student).where(Student.activity_id == activity_id, Student.is_active.is_(True))).all()
    mentors = db.scalars(select(Mentor).where(Mentor.activity_id == activity_id, Mentor.is_participating.is_(True))).all()
    tasks = db.scalars(select(StudentDirectionTask).where(StudentDirectionTask.activity_id == activity_id)).all()
    mds = db.scalars(select(MajorDirection).where(MajorDirection.activity_id == activity_id)).all()
    pre_assigns = db.scalars(select(PreAssignment).where(PreAssignment.activity_id == activity_id)).all()

    dir_map = {d.id: d for d in directions}
    major_map = {m.id: m for m in majors}
    active_student_ids = {s.id for s in students}
    pre_by_dir: dict[int, list[PreAssignment]] = {}
    for pa in pre_assigns:
        pre_by_dir.setdefault(pa.direction_id, []).append(pa)

    # 1. 学生名单完整性
    s_issues: list[str] = []
    if not students:
        s_issues.append("尚未导入任何启用状态的学生")
    for s in students:
        if not s.student_no.strip() or not s.name.strip():
            s_issues.append(f"学生记录 ID={s.id} 缺少学号或姓名")
        if s.major_id not in major_map:
            s_issues.append(f"学生 {s.student_no} 所属专业未启用或不存在")
    sim_students = sum(1 for s in students if s.is_simulated)
    checks.append({
        "code": "student_completeness",
        "title": "学生名单完整性",
        "passed": len(s_issues) == 0,
        "detail": (
            f"共 {len(students)} 名启用学生（其中模拟数据 {sim_students} 人）"
            if not s_issues else "；".join(s_issues[:5])
        ),
        "issues": s_issues[:20],
        "warning": f"当前包含 {sim_students} 名模拟测试学生，正式上线前请替换为真实名单" if sim_students else "",
    })

    # 2. 导师名单完整性
    m_issues: list[str] = []
    if not mentors:
        m_issues.append("尚未导入任何参与本次活动的导师")
    for m in mentors:
        if not m.mentor_code.strip() or not m.name.strip():
            m_issues.append(f"导师记录 ID={m.id} 缺少唯一编号或姓名")
        if m.direction_id not in dir_map:
            m_issues.append(f"导师 {m.mentor_code} 所属方向未启用或不存在")
    sim_mentors = sum(1 for m in mentors if m.is_simulated)
    checks.append({
        "code": "mentor_completeness",
        "title": "导师名单完整性",
        "passed": len(m_issues) == 0,
        "detail": (
            f"共 {len(mentors)} 名参与导师（其中模拟数据 {sim_mentors} 人）"
            if not m_issues else "；".join(m_issues[:5])
        ),
        "issues": m_issues[:20],
        "warning": f"当前包含 {sim_mentors} 名模拟测试导师，正式上线前请替换为真实名单" if sim_mentors else "",
    })

    # 3. 学号及导师编号重复情况
    dup_s = [k for k, v in Counter(s.student_no.strip() for s in students).items() if v > 1]
    dup_m = [k for k, v in Counter(m.mentor_code.strip() for m in mentors).items() if v > 1]
    dup_issues = []
    if dup_s:
        dup_issues.append(f"重复学号: {', '.join(dup_s[:5])}")
    if dup_m:
        dup_issues.append(f"重复导师编号: {', '.join(dup_m[:5])}")
    checks.append({
        "code": "uniqueness",
        "title": "学号与导师编号唯一性",
        "passed": len(dup_issues) == 0,
        "detail": "全部学号与导师编号均唯一" if not dup_issues else "；".join(dup_issues),
        "issues": dup_issues,
        "warning": "",
    })

    # 4. 导师最低与最高指导人数合法性
    bound_issues = []
    for m in mentors:
        if m.min_students < 0 or m.max_students < m.min_students:
            bound_issues.append(f"导师 {m.mentor_code}({m.name}) 上下限非法: {m.min_students}~{m.max_students}")
        if m.weight <= Decimal("0"):
            bound_issues.append(f"导师 {m.mentor_code}({m.name}) 权重必须大于 0")
    checks.append({
        "code": "mentor_bounds",
        "title": "导师上下限与权重合法性",
        "passed": len(bound_issues) == 0,
        "detail": "全部参与导师 min/max/weight 合法" if not bound_issues else "；".join(bound_issues[:5]),
        "issues": bound_issues[:20],
        "warning": "",
    })

    # 5. 学生抽签任务合法性（含多抽名额锁定检查）
    task_issues = []
    tasks_by_student: dict[int, list[StudentDirectionTask]] = {}
    for t in tasks:
        if t.student_id in active_student_ids:
            tasks_by_student.setdefault(t.student_id, []).append(t)

    md_by_major: dict[int, list[MajorDirection]] = {}
    for md in mds:
        md_by_major.setdefault(md.major_id, []).append(md)

    for s in students:
        s_tasks = tasks_by_student.get(s.id, [])
        if not s_tasks:
            task_issues.append(f"学生 {s.student_no} 尚未生成任何方向抽签任务")
            continue
        maj = major_map.get(s.major_id)
        expected_dirs = {md.direction_id for md in md_by_major.get(s.major_id, []) if md.direction_id in dir_map}
        allowed_dirs = set(expected_dirs)
        if maj and maj.extra_quota_count > 0 and maj.extra_quota_direction_id and maj.extra_quota_direction_id in dir_map:
            allowed_dirs.add(maj.extra_quota_direction_id)
        actual_dirs = {t.direction_id for t in s_tasks if t.required_count > 0}
        if expected_dirs and not expected_dirs.issubset(actual_dirs):
            task_issues.append(f"学生 {s.student_no} 缺少所属专业配置的方向任务")
        extra_dirs = actual_dirs - allowed_dirs
        if extra_dirs:
            task_issues.append(f"学生 {s.student_no} 存在超出所属专业配置的方向任务")

    for maj in majors:
        if maj.extra_quota_count > 0 and maj.extra_quota_direction_id:
            dir_obj = dir_map.get(maj.extra_quota_direction_id)
            md_obj = next(
                (x for x in md_by_major.get(maj.id, []) if x.direction_id == maj.extra_quota_direction_id),
                None,
            )
            base_cnt = md_obj.default_draw_count if md_obj else 1
            extra_delta = max(1, maj.extra_draw_per_student or 1)
            extra_assigned = sum(
                1
                for s in students
                if s.major_id == maj.id
                for t in tasks_by_student.get(s.id, [])
                if t.direction_id == maj.extra_quota_direction_id and t.required_count == base_cnt + extra_delta
            )
            if extra_assigned != maj.extra_quota_count:
                task_issues.append(
                    f"专业「{maj.name}」在「{dir_obj.name if dir_obj else ''}」应有 {maj.extra_quota_count} 名学生多抽 {extra_delta} 次，当前为 {extra_assigned} 名"
                )
            if not maj.extra_quota_locked:
                task_issues.append(f"专业「{maj.name}」的多抽学生名单尚未确认并锁定")

    if pre_assigns:
        task_issues.append(f"当前存在 {len(pre_assigns)} 条历史定向指定导师记录；依据最终规则不允许指定具体导师，请清理后再发布")

    checks.append({
        "code": "student_tasks",
        "title": "学生抽签任务与多抽锁定",
        "passed": len(task_issues) == 0,
        "detail": (
            f"全部启用学生任务完整（总抽签次数 {sum(t.required_count for s in students for t in tasks_by_student.get(s.id, []))}，含先行定向备案 {len(pre_assigns)} 组）"
            if not task_issues else "；".join(task_issues[:5])
        ),
        "issues": task_issues[:20],
        "warning": "",
    })

    # 6. 各方向供需名额匹配（计入先行定向备案扣减）
    cap_issues = []
    dir_stats: list[dict[str, Any]] = []
    for d in directions:
        d_mentors = [m for m in mentors if m.direction_id == d.id]
        d_pres = pre_by_dir.get(d.id, [])
        pre_by_m: dict[int, int] = {}
        pre_by_s: dict[int, int] = {}
        for pa in d_pres:
            pre_by_m[pa.mentor_id] = pre_by_m.get(pa.mentor_id, 0) + 1
            pre_by_s[pa.student_id] = pre_by_s.get(pa.student_id, 0) + 1
        req_total = sum(
            t.required_count
            for s in students
            for t in tasks_by_student.get(s.id, [])
            if t.direction_id == d.id
        )
        rem_req = max(0, req_total - len(d_pres))
        l_sum = sum(m.min_students for m in d_mentors)
        u_sum = sum(m.max_students for m in d_mentors)
        eff_l = sum(max(0, m.min_students - pre_by_m.get(m.id, 0)) for m in d_mentors)
        eff_u = sum(m.max_students - pre_by_m.get(m.id, 0) for m in d_mentors)
        ok = (l_sum <= req_total <= u_sum) and (eff_l <= rem_req <= eff_u) and (req_total == 0 or len(d_mentors) > 0)
        if not ok:
            cap_issues.append(f"方向「{d.name}」供需不匹配: 总需求 {req_total}(备案 {len(d_pres)}, 待随机 {rem_req})，剩余容量 {eff_l}~{eff_u}")
        dir_stats.append({
            "direction_id": d.id,
            "direction_name": d.name,
            "mentor_count": len(d_mentors),
            "required_total": req_total,
            "pre_assigned_count": len(d_pres),
            "min_sum": l_sum,
            "max_sum": u_sum,
            "extra_needed": rem_req - eff_l,
            "pool_generated": d.pool_generated,
            "ok": ok,
        })
    checks.append({
        "code": "direction_capacity",
        "title": "各方向供需名额匹配",
        "passed": len(cap_issues) == 0,
        "detail": (
            f"全部方向均满足 L ≤ T ≤ U（扣除 {len(pre_assigns)} 组先行备案后仍严格守恒）"
            if not cap_issues else "；".join(cap_issues)
        ),
        "issues": cap_issues,
        "warning": "",
    })

    # 7. 全局分配可行性检查（确保扣除先行备案后不存在死锁约束）
    feas_issues = []
    for d in directions:
        d_mentors = [m for m in mentors if m.direction_id == d.id]
        mentor_groups = {m.id: (m.sub_group or "").strip() for m in d_mentors}
        d_pres = pre_by_dir.get(d.id, [])
        pre_by_m: dict[int, int] = {}
        pre_by_s: dict[int, int] = {}
        pre_groups_by_s: dict[int, set[str]] = {}
        pre_pairs: set[tuple[int, int]] = set()
        for pa in d_pres:
            pre_by_m[pa.mentor_id] = pre_by_m.get(pa.mentor_id, 0) + 1
            pre_by_s[pa.student_id] = pre_by_s.get(pa.student_id, 0) + 1
            pre_pairs.add((pa.student_id, pa.mentor_id))
            if d.enforce_group_mutex:
                g = mentor_groups.get(pa.mentor_id, "")
                if g:
                    used_g = pre_groups_by_s.setdefault(pa.student_id, set())
                    if g in used_g:
                        feas_issues.append(f"方向「{d.name}」先行备案存在同专业分组（{g}组）冲突")
                    used_g.add(g)

        s_rem: dict[int, int] = {}
        req_total = 0
        for s in students:
            for t in tasks_by_student.get(s.id, []):
                if t.direction_id == d.id and t.required_count > 0:
                    req_total += t.required_count
                    rem = t.required_count - pre_by_s.get(s.id, 0)
                    if rem < 0:
                        feas_issues.append(f"方向「{d.name}」学生 {s.name} 先行备案数超过应抽次数")
                    elif rem > 0:
                        s_rem[s.id] = rem
        rem_total = sum(s_rem.values())
        if req_total == 0:
            continue
        if any(r > len(d_mentors) for r in s_rem.values()):
            feas_issues.append(f"方向「{d.name}」有学生需抽人数超过该方向可用导师总数")
            continue
        try:
            eff_specs = [
                MentorQuotaSpec(m.id, max(0, m.min_students - pre_by_m.get(m.id, 0)), m.max_students - pre_by_m.get(m.id, 0), Decimal(str(m.weight)))
                for m in d_mentors
            ]
            if d.pool_generated:
                # 已生成签池时核对 总分配签池 = total_req 且剩余可用分配可行
                total_alloc = sum(m.allocated_tickets for m in d_mentors)
                if total_alloc != req_total:
                    feas_issues.append(f"方向「{d.name}」已生成签池总数({total_alloc})与当前学生需求({req_total})不一致，请重新生成签池")
                    continue
                if d.pre_assigned_count != len(d_pres):
                    feas_issues.append(f"方向「{d.name}」定向备案数量已变更，请重新生成签池")
                    continue
                m_rem = {m.id: max(0, m.allocated_tickets - pre_by_m.get(m.id, 0)) for m in d_mentors if m.allocated_tickets - pre_by_m.get(m.id, 0) > 0}
            else:
                pool_res = generate_direction_pool(
                    eff_specs,
                    rem_total,
                    enforce_group_mutex=d.enforce_group_mutex,
                    mentor_groups=mentor_groups,
                    student_rem=s_rem,
                    drawn_pairs=pre_pairs,
                )
                m_rem = pool_res.mentor_allocations
            if rem_total > 0 and not check_remaining_feasibility(
                s_rem,
                m_rem,
                pre_pairs,
                enforce_group_mutex=d.enforce_group_mutex,
                mentor_groups=mentor_groups,
            ):
                feas_issues.append(f"方向「{d.name}」存在不可完成的分配约束（二部图匹配无解）")
        except LotteryError as exc:
            feas_issues.append(f"方向「{d.name}」: {exc}")

    checks.append({
        "code": "feasibility",
        "title": "分配约束可行性校验",
        "passed": len(feas_issues) == 0,
        "detail": "全部方向二部图匹配检验通过，不存在死锁无解约束" if not feas_issues else "；".join(feas_issues),
        "issues": feas_issues,
        "warning": "",
    })

    # 额外提示：签池是否全部生成
    pools_ready = all(d.pool_generated for d in directions if sum(t.required_count for s in students for t in tasks_by_student.get(s.id, []) if t.direction_id == d.id) > 0)
    all_passed = all(c["passed"] for c in checks)

    return {
        "activity_id": activity_id,
        "all_passed": all_passed,
        "pools_ready": pools_ready,
        "can_publish": all_passed and pools_ready,
        "checks": checks,
        "directions": dir_stats,
    }
