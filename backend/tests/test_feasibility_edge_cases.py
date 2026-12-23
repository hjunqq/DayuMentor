"""多抽多签易死锁极端场景 + 权重额外签 + 边界校验单元测试。"""
from decimal import Decimal
import pytest

from app.services.lottery_engine import (
    LotteryError,
    MentorQuotaSpec,
    check_remaining_feasibility,
    generate_direction_pool,
    pick_ticket_for_student,
)


def test_deadlock_prevention_1000_rounds():
    """构造 5 名学生每人抽 2 次，4 名导师名额为 [3, 3, 2, 2]（总签 10，极易死锁）。
    验证启用 Dinic 可行性检查后 1,000 轮 100% 零死锁、零重复导师、签池清空。
    """
    specs = [
        MentorQuotaSpec(1, 3, 3),
        MentorQuotaSpec(2, 3, 3),
        MentorQuotaSpec(3, 2, 2),
        MentorQuotaSpec(4, 2, 2),
    ]
    for _ in range(1000):
        pool = generate_direction_pool(specs, 10)
        tickets = [(i + 1, tk.mentor_id) for i, tk in enumerate(pool.tickets)]
        student_rem = {1: 2, 2: 2, 3: 2, 4: 2, 5: 2}
        mentor_rem = dict(pool.mentor_allocations)
        drawn_pairs: set[tuple[int, int]] = set()
        assert check_remaining_feasibility(student_rem, mentor_rem, drawn_pairs)

        order = [1, 2, 3, 4, 5, 5, 4, 3, 2, 1]
        for sid in order:
            tid, mid = pick_ticket_for_student(sid, tickets, student_rem, mentor_rem, drawn_pairs)
            assert (sid, mid) not in drawn_pairs
            tickets = [t for t in tickets if t[0] != tid]
            student_rem[sid] -= 1
            mentor_rem[mid] -= 1
            drawn_pairs.add((sid, mid))

        assert not tickets
        assert len(drawn_pairs) == 10
        assert all(v == 0 for v in student_rem.values())
        assert all(v == 0 for v in mentor_rem.values())


def test_weighted_extra_tickets_bias():
    """验证管理员配置差异化权重仅影响额外签生成概率。"""
    specs = [
        MentorQuotaSpec(1, 1, 2, Decimal("5.0")),
        MentorQuotaSpec(2, 1, 2, Decimal("1.0")),
        MentorQuotaSpec(3, 1, 1, Decimal("99.0")),  # min=max 不应获得额外签
    ]
    hits = {1: 0, 2: 0, 3: 0}
    for _ in range(3000):
        pool = generate_direction_pool(specs, 4)  # L=3, R=1
        for tk in pool.tickets:
            if tk.ticket_type == "EXTRA":
                hits[tk.mentor_id] += 1
    assert hits[3] == 0
    # 理论比例 5:1 => mentor1 ≈ 83.3%
    ratio = hits[1] / 3000.0
    assert 0.78 <= ratio <= 0.88


def test_invalid_capacity_bounds():
    specs = [MentorQuotaSpec(1, 2, 3), MentorQuotaSpec(2, 2, 2)]
    with pytest.raises(LotteryError):
        generate_direction_pool(specs, 3)  # < L=4
    with pytest.raises(LotteryError):
        generate_direction_pool(specs, 6)  # > U=5
