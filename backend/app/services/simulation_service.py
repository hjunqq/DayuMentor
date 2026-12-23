"""独立沙箱模拟抽签服务：严格隔离正式数据表，仅内存运行并记录统计至 simulation_runs。"""
from collections import Counter
from decimal import Decimal
import json
import secrets
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import (
    Direction,
    Major,
    MajorDirection,
    Mentor,
    PreAssignment,
    SimulationMode,
    SimulationRun,
    Student,
    StudentDirectionTask,
)
from app.services.lottery_engine import (
    LotteryError,
    MentorQuotaSpec,
    generate_direction_pool,
    pick_ticket_for_student,
    select_extra_draw_students,
    summarize_distribution,
)


def run_simulation(
    db: Session,
    *,
    activity_id: int,
    admin_id: int | None,
    rounds: int = 1,
) -> SimulationRun:
    rounds = max(1, min(int(rounds), 2000))
    mode = SimulationMode.SINGLE if rounds == 1 else SimulationMode.BATCH

    majors = db.scalars(select(Major).where(Major.activity_id == activity_id, Major.is_enabled.is_(True))).all()
    directions = db.scalars(
        select(Direction).where(Direction.activity_id == activity_id, Direction.is_enabled.is_(True)).order_by(Direction.sort_order, Direction.id)
    ).all()
    students = db.scalars(select(Student).where(Student.activity_id == activity_id, Student.is_active.is_(True))).all()
    mentors = db.scalars(select(Mentor).where(Mentor.activity_id == activity_id, Mentor.is_participating.is_(True))).all()
    tasks = db.scalars(select(StudentDirectionTask).where(StudentDirectionTask.activity_id == activity_id)).all()
    mds = db.scalars(select(MajorDirection).where(MajorDirection.activity_id == activity_id)).all()
    pre_assigns = db.scalars(select(PreAssignment).where(PreAssignment.activity_id == activity_id)).all()

    mentors_by_dir: dict[int, list[Mentor]] = {}
    for m in mentors:
        mentors_by_dir.setdefault(m.direction_id, []).append(m)
    pre_by_dir: dict[int, list[PreAssignment]] = {}
    for pa in pre_assigns:
        pre_by_dir.setdefault(pa.direction_id, []).append(pa)

    tasks_by_student_dir: dict[tuple[int, int], int] = {}
    for t in tasks:
        tasks_by_student_dir[(t.student_id, t.direction_id)] = t.required_count

    md_default_map: dict[tuple[int, int], int] = {(md.major_id, md.direction_id): md.default_draw_count for md in mds}
    students_by_major: dict[int, list[Student]] = {}
    for s in students:
        students_by_major.setdefault(s.major_id, []).append(s)

    mentor_freq: dict[int, Counter[int]] = {m.id: Counter() for m in mentors}
    dir_dist_totals: dict[int, Counter[int]] = {d.id: Counter() for d in directions}
    violations: list[str] = []
    single_sample: list[dict[str, Any]] = []
    all_passed = True

    for r_idx in range(rounds):
        # 在模拟内存中拷贝每位学生各方向的需求次数；若某专业未锁定随机多抽，则每轮模拟也随机产生
        round_tasks = dict(tasks_by_student_dir)
        for maj in majors:
            if maj.extra_quota_count > 0 and maj.extra_quota_direction_id and not maj.extra_quota_locked:
                m_students = [s.id for s in students_by_major.get(maj.id, [])]
                if len(m_students) >= maj.extra_quota_count:
                    base_cnt = md_default_map.get((maj.id, maj.extra_quota_direction_id), 1)
                    extra_delta = max(1, maj.extra_draw_per_student or 1)
                    picked = set(select_extra_draw_students(m_students, maj.extra_quota_count))
                    for sid in m_students:
                        round_tasks[(sid, maj.extra_quota_direction_id)] = base_cnt + (extra_delta if sid in picked else 0)

        for d in directions:
            d_mentors = mentors_by_dir.get(d.id, [])
            d_pres = pre_by_dir.get(d.id, [])
            pre_by_m: dict[int, int] = {}
            pre_by_s: dict[int, int] = {}
            drawn_pairs: set[tuple[int, int]] = set()
            assigned_by_mentor: Counter[int] = Counter()
            mentor_lookup = {m.id: m for m in d_mentors}
            mentor_groups = {m.id: (m.sub_group or "").strip() for m in d_mentors}
            student_lookup = {s.id: s for s in students}

            for pa in d_pres:
                pre_by_m[pa.mentor_id] = pre_by_m.get(pa.mentor_id, 0) + 1
                pre_by_s[pa.student_id] = pre_by_s.get(pa.student_id, 0) + 1
                drawn_pairs.add((pa.student_id, pa.mentor_id))
                assigned_by_mentor[pa.mentor_id] += 1
                if r_idx == 0 and pa.student_id in student_lookup and pa.mentor_id in mentor_lookup:
                    st = student_lookup[pa.student_id]
                    mt = mentor_lookup[pa.mentor_id]
                    single_sample.append({
                        "direction_name": d.name,
                        "student_no": st.student_no,
                        "student_name": st.name,
                        "mentor_code": mt.mentor_code,
                        "mentor_name": mt.name,
                        "mentor_college": mt.college,
                        "mentor_title": mt.title,
                        "source": "PRE_ASSIGNED",
                    })

            student_rem: dict[int, int] = {}
            total_req = 0
            for s in students:
                req = round_tasks.get((s.id, d.id), 0)
                if req > 0:
                    total_req += req
                    rem = req - pre_by_s.get(s.id, 0)
                    if rem > 0:
                        student_rem[s.id] = rem
            random_req = sum(student_rem.values())
            if total_req == 0:
                continue
            specs = [
                MentorQuotaSpec(m.id, max(0, m.min_students - pre_by_m.get(m.id, 0)), m.max_students - pre_by_m.get(m.id, 0), Decimal(str(m.weight)))
                for m in d_mentors
            ]
            try:
                pool = generate_direction_pool(
                    specs,
                    random_req,
                    enforce_group_mutex=d.enforce_group_mutex,
                    mentor_groups=mentor_groups,
                    student_rem=student_rem,
                    drawn_pairs=drawn_pairs,
                )
            except LotteryError as exc:
                all_passed = False
                violations.append(f"第{r_idx + 1}轮 [{d.name}]: {exc}")
                continue

            ticket_list = [(i + 1, tk.mentor_id) for i, tk in enumerate(pool.tickets)]
            mentor_rem = dict(pool.mentor_allocations)
            order = [sid for sid, req in student_rem.items() for _ in range(req)]
            for i in range(len(order) - 1, 0, -1):
                j = secrets.randbelow(i + 1)
                order[i], order[j] = order[j], order[i]

            try:
                for sid in order:
                    tid, mid = pick_ticket_for_student(
                        sid,
                        ticket_list,
                        student_rem,
                        mentor_rem,
                        drawn_pairs,
                        enforce_group_mutex=d.enforce_group_mutex,
                        mentor_groups=mentor_groups,
                    )
                    idx = next(k for k, it in enumerate(ticket_list) if it[0] == tid)
                    ticket_list[idx] = ticket_list[-1]
                    ticket_list.pop()
                    student_rem[sid] -= 1
                    mentor_rem[mid] -= 1
                    drawn_pairs.add((sid, mid))
                    assigned_by_mentor[mid] += 1
                    if r_idx == 0:
                        st = student_lookup[sid]
                        mt = mentor_lookup[mid]
                        single_sample.append({
                            "direction_name": d.name,
                            "student_no": st.student_no,
                            "student_name": st.name,
                            "mentor_code": mt.mentor_code,
                            "mentor_name": mt.name,
                            "mentor_college": mt.college,
                            "mentor_title": mt.title,
                            "mentor_sub_group": mt.sub_group or "",
                            "source": "SIMULATED_RANDOM",
                        })
            except LotteryError as exc:
                all_passed = False
                violations.append(f"第{r_idx + 1}轮 [{d.name}] 抽签失败: {exc}")
                continue

            if d.enforce_group_mutex:
                stu_groups: dict[int, set[str]] = {}
                for s_i, m_i in drawn_pairs:
                    g = mentor_groups.get(m_i, "")
                    if g:
                        used_g = stu_groups.setdefault(s_i, set())
                        if g in used_g:
                            all_passed = False
                            violations.append(f"第{r_idx + 1}轮 [{d.name}] 学生ID={s_i} 出现同专业分组({g}组)重复")
                        used_g.add(g)

            if ticket_list:
                all_passed = False
                violations.append(f"第{r_idx + 1}轮 [{d.name}] 签池未清空: 剩余 {len(ticket_list)}")
            if len(drawn_pairs) != total_req:
                all_passed = False
                violations.append(f"第{r_idx + 1}轮 [{d.name}] 出现重复师生关系")

            for m in d_mentors:
                c = assigned_by_mentor[m.id]
                if not (m.min_students <= c <= m.max_students):
                    all_passed = False
                    violations.append(f"第{r_idx + 1}轮 导师 {m.mentor_code} 人数越界: {c} 不在 [{m.min_students},{m.max_students}]")
                mentor_freq[m.id][c] += 1

            round_dist = summarize_distribution(assigned_by_mentor[m.id] for m in d_mentors)
            for k, v in round_dist.items():
                dir_dist_totals[d.id][k] += v

    # 整理汇总报表
    mentor_stats = []
    for m in mentors:
        freq_map = {str(k): mentor_freq[m.id][k] for k in sorted(mentor_freq[m.id].keys())}
        mentor_stats.append({
            "mentor_id": m.id,
            "mentor_code": m.mentor_code,
            "name": m.name,
            "direction_id": m.direction_id,
            "direction_name": next((d.name for d in directions if d.id == m.direction_id), ""),
            "min_students": m.min_students,
            "max_students": m.max_students,
            "weight": float(m.weight),
            "freq": freq_map,
            "avg_students": round(sum(k * v for k, v in mentor_freq[m.id].items()) / rounds, 3),
        })

    direction_summary = []
    for d in directions:
        dist_avg = {str(k): round(v / rounds, 2) for k, v in sorted(dir_dist_totals[d.id].items())}
        direction_summary.append({
            "direction_id": d.id,
            "direction_name": d.name,
            "avg_distribution": dist_avg,
        })

    summary = {
        "rounds": rounds,
        "all_passed": all_passed,
        "violation_count": len(violations),
        "violations": violations[:20],
        "direction_summary": direction_summary,
        "mentor_stats": mentor_stats,
        "note": "本次模拟完全在隔离沙箱内存中运行，与正式签池及正式抽签结果物理隔离，不可用于替代或指定正式结果。",
    }

    run = SimulationRun(
        activity_id=activity_id,
        admin_id=admin_id,
        mode=mode,
        rounds=rounds,
        all_passed=all_passed,
        summary_json=json.dumps(summary, ensure_ascii=False),
        sample_json=json.dumps(single_sample[:500], ensure_ascii=False),
    )
    db.add(run)
    db.flush()
    return run
