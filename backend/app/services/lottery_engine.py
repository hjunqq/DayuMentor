"""核心抽签算法引擎（纯内存、无副作用、无硬编码业务参数）。

机制：导师保底名额 + 额外名额安全随机分配 + 学生不放回抽签 + Dinic 最大流剩余可行性检查。
随机源：全程使用 secrets.randbelow（密码学安全无偏随机整数，杜绝取模偏差）。
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from decimal import Decimal
import secrets
from typing import Iterable, Sequence


class LotteryError(ValueError):
    """抽签算法约束或输入不合法错误。"""


@dataclass(frozen=True)
class MentorQuotaSpec:
    mentor_id: int
    min_students: int
    max_students: int
    weight: Decimal = Decimal("1")


@dataclass(frozen=True)
class GeneratedTicket:
    mentor_id: int
    ticket_type: str  # "BASE" | "EXTRA"


@dataclass(frozen=True)
class PoolGenerationResult:
    tickets: list[GeneratedTicket]
    total_required: int
    min_capacity_sum: int
    max_capacity_sum: int
    base_count: int
    extra_count: int
    mentor_allocations: dict[int, int]


def select_extra_draw_students(student_ids: Sequence[int], extra_count: int) -> list[int]:
    """使用 Fisher-Yates + secrets.randbelow 严格等概率不放回选取 extra_count 名学生。"""
    if extra_count < 0:
        raise LotteryError("额外抽签人数不能为负数")
    if extra_count == 0:
        return []
    if extra_count > len(student_ids):
        raise LotteryError(f"额外抽签人数（{extra_count}）超过该专业学生总数（{len(student_ids)}）")

    pool = list(student_ids)
    n = len(pool)
    for i in range(extra_count):
        j = i + secrets.randbelow(n - i)
        pool[i], pool[j] = pool[j], pool[i]
    return pool[:extra_count]


def _pick_weighted_index(weights_int: Sequence[int]) -> int:
    """给定正整数权重列表，使用 secrets.randbelow 无偏随机抽取下标。"""
    total = sum(weights_int)
    if total <= 0:
        raise LotteryError("候选导师权重之和必须大于 0")
    r = secrets.randbelow(total)
    acc = 0
    for idx, w in enumerate(weights_int):
        acc += w
        if r < acc:
            return idx
    return len(weights_int) - 1


def _can_complete_group_pool(
    active_students: Sequence[tuple[int, int]],
    total_req: int,
    group_lower: dict[str, int],
    group_upper: dict[str, int],
    ungrouped_lower: dict[int, int],
    ungrouped_upper: dict[int, int],
    drawn_groups_by_s: dict[int, set[str]],
    ungrouped_conflicts: set[tuple[int, int]],
) -> bool:
    """单次带下界 Dinic 最大流判定：在跨专业分组互斥约束下，当前各组下界与上界是否仍存在可行完满分配。

    网络构造（令 L_tot = sum(L_all), OPT 为弹性容量节点）：
    - SRC -> Student(s) [d_s] （当无未分组导师时，按 (d_s, frozenset(used_groups)) 精确等价类压缩）
    - Student -> Group(g) [1] （压缩节点容量为等价类人数 c）
    - x -> SNK [L_x] （强制下界）
    - x -> OPT [U_x - L_x] （可选弹性上界）
    - OPT -> SNK [total_req - L_tot]
    满流 total_req 当且仅当 L_x <= flow(x) <= U_x 对所有组/未分组导师成立且所有学生需求满足。
    """
    l_tot = sum(group_lower.values()) + sum(ungrouped_lower.values())
    u_tot = sum(group_upper.values()) + sum(ungrouped_upper.values())
    if total_req < l_tot or total_req > u_tot:
        return False
    if total_req == 0:
        return True

    groups_list = [
        (g, group_lower.get(g, 0), group_upper[g])
        for g in group_upper
        if group_upper[g] > 0
    ]
    ungrouped_list = [
        (m, ungrouped_lower.get(m, 0), ungrouped_upper[m])
        for m in ungrouped_upper
        if ungrouped_upper[m] > 0
    ]

    # 快速必要条件检查
    for g, lg, ug in groups_list:
        if lg > ug:
            return False
        cap_students = sum(
            1 for s, _ in active_students if g not in drawn_groups_by_s.get(s, ())
        )
        if lg > cap_students:
            return False
    for m, lm, um in ungrouped_list:
        if lm > um:
            return False
        cap_students = sum(
            1 for s, _ in active_students if (s, m) not in ungrouped_conflicts
        )
        if lm > cap_students:
            return False

    num_g = len(groups_list)
    num_u = len(ungrouped_list)

    # 当全员均有非空专业分组时，按 (d, frozenset(used_groups)) 精确等价类压缩学生节点
    if num_u == 0:
        class_counts: dict[tuple[int, frozenset[str]], int] = {}
        for s, d in active_students:
            used_f = frozenset(drawn_groups_by_s.get(s, ()))
            avail_g = sum(1 for g, _, _ in groups_list if g not in used_f)
            if avail_g < d:
                return False
            key = (d, used_f)
            class_counts[key] = class_counts.get(key, 0) + 1

        classes = list(class_counts.items())
        num_c = len(classes)
        src = 0
        c_off = 1
        g_off = c_off + num_c
        opt = g_off + num_g
        snk = opt + 1
        dinic = _Dinic(snk + 1)
        dinic.add_edge(opt, snk, total_req - l_tot)

        for j, (g, lg, ug) in enumerate(groups_list):
            if lg > 0:
                dinic.add_edge(g_off + j, snk, lg)
            if ug > lg:
                dinic.add_edge(g_off + j, opt, ug - lg)

        for i, ((d, used_f), cnt) in enumerate(classes):
            cu = c_off + i
            dinic.add_edge(src, cu, cnt * d)
            for j, (g, _, _) in enumerate(groups_list):
                if g not in used_f:
                    dinic.add_edge(cu, g_off + j, cnt)

        return dinic.max_flow(src, snk) == total_req

    # 含无分组导师的通用逐学生精确网络
    for s, d in active_students:
        used_g = drawn_groups_by_s.get(s, ())
        avail_g = sum(1 for g, _, _ in groups_list if g not in used_g)
        avail_u = sum(1 for m, _, _ in ungrouped_list if (s, m) not in ungrouped_conflicts)
        if avail_g + avail_u < d:
            return False

    num_s = len(active_students)
    src = 0
    s_off = 1
    g_off = s_off + num_s
    u_off = g_off + num_g
    opt = u_off + num_u
    snk = opt + 1
    dinic = _Dinic(snk + 1)
    dinic.add_edge(opt, snk, total_req - l_tot)

    for j, (_, lg, ug) in enumerate(groups_list):
        if lg > 0:
            dinic.add_edge(g_off + j, snk, lg)
        if ug > lg:
            dinic.add_edge(g_off + j, opt, ug - lg)

    for k, (_, lm, um) in enumerate(ungrouped_list):
        if lm > 0:
            dinic.add_edge(u_off + k, snk, lm)
        if um > lm:
            dinic.add_edge(u_off + k, opt, um - lm)

    for i, (s, d) in enumerate(active_students):
        su = s_off + i
        dinic.add_edge(src, su, d)
        used_g = drawn_groups_by_s.get(s, ())
        for j, (g, _, _) in enumerate(groups_list):
            if g not in used_g:
                dinic.add_edge(su, g_off + j, 1)
        for k, (m, _, _) in enumerate(ungrouped_list):
            if (s, m) not in ungrouped_conflicts:
                dinic.add_edge(su, u_off + k, 1)

    return dinic.max_flow(src, snk) == total_req


def generate_direction_pool(
    mentors: Sequence[MentorQuotaSpec],
    total_required: int,
    *,
    enforce_group_mutex: bool = False,
    mentor_groups: dict[int, str] | None = None,
    student_rem: dict[int, int] | None = None,
    drawn_pairs: set[tuple[int, int]] | None = None,
) -> PoolGenerationResult:
    """按单个方向独立生成签池。

    保证：
    1. L = sum(min) <= T <= sum(max) = U
    2. 每位导师先获得 min 张 BASE 保底签
    3. 剩余 R = T - L 张 EXTRA 额外签从尚未达到 max 的导师中随机抽取
       - 所有候选权重相等时直接 secrets.randbelow(len)
       - 存在差异化权重时缩放为精确整数按权重无偏抽取（仅影响签池生成）
       - min == max 的导师永不参与额外签抽取
    4. 若开启 enforce_group_mutex 并传入 mentor_groups 与 student_rem，则在每步补充额外签时
       动态执行带下界 Dinic 分组容量可行性检查，自动剪枝会导致后续跨组互斥死局的分组候选，
       确保生成的签池 100% 存在完满合法分配方案（如环境工程恒为 17+17，力学恒为 16+15+15）。
    5. 生成签池总数严格等于 T
    """
    if total_required < 0:
        raise LotteryError("方向总需求签数不能为负数")
    if total_required > 0 and not mentors:
        raise LotteryError("该方向无参与导师，无法生成签池")

    seen_ids: set[int] = set()
    min_sum = 0
    max_sum = 0
    for m in mentors:
        if m.mentor_id in seen_ids:
            raise LotteryError(f"导师 ID 重复: {m.mentor_id}")
        seen_ids.add(m.mentor_id)
        if m.min_students < 0:
            raise LotteryError(f"导师 {m.mentor_id} 的最低指导人数不能为负数")
        if m.max_students < m.min_students:
            raise LotteryError(f"导师 {m.mentor_id} 的最高指导人数小于最低指导人数")
        if m.weight <= 0:
            raise LotteryError(f"导师 {m.mentor_id} 的抽签权重必须大于 0")
        min_sum += m.min_students
        max_sum += m.max_students

    if total_required < min_sum:
        raise LotteryError(
            f"总需求签数（{total_required}）小于导师保底名额之和（{min_sum}），无法满足最低指导人数约束"
        )
    if total_required > max_sum:
        raise LotteryError(
            f"总需求签数（{total_required}）大于导师最高名额之和（{max_sum}），名额不足"
        )

    use_group_constraint = (
        enforce_group_mutex
        and mentor_groups is not None
        and student_rem is not None
        and total_required > 0
    )

    active_students: list[tuple[int, int]] = []
    drawn_groups_by_s: dict[int, set[str]] = {}
    ungrouped_conflicts: set[tuple[int, int]] = set()
    group_lower: dict[str, int] = {}
    group_upper: dict[str, int] = {}
    ungrouped_lower: dict[int, int] = {}
    ungrouped_upper: dict[int, int] = {}
    group_by_mentor: dict[int, str] = {}

    if use_group_constraint:
        assert mentor_groups is not None and student_rem is not None
        active_students = [(s, d) for s, d in student_rem.items() if d > 0]
        s_total = sum(d for _, d in active_students)
        if s_total != total_required:
            raise LotteryError(
                f"学生需求总次数（{s_total}）与签池目标总数（{total_required}）不一致"
            )
        s_set = {s for s, _ in active_students}
        if drawn_pairs:
            for s, mid in drawn_pairs:
                if s not in s_set:
                    continue
                g = (mentor_groups.get(mid) or "").strip()
                if g:
                    drawn_groups_by_s.setdefault(s, set()).add(g)
                else:
                    ungrouped_conflicts.add((s, mid))

        for m in mentors:
            g = (mentor_groups.get(m.mentor_id) or "").strip()
            group_by_mentor[m.mentor_id] = g
            if g:
                group_lower[g] = group_lower.get(g, 0) + m.min_students
                group_upper[g] = group_upper.get(g, 0) + m.max_students
            else:
                ungrouped_lower[m.mentor_id] = m.min_students
                ungrouped_upper[m.mentor_id] = m.max_students

        if not _can_complete_group_pool(
            active_students,
            total_required,
            group_lower,
            group_upper,
            ungrouped_lower,
            ungrouped_upper,
            drawn_groups_by_s,
            ungrouped_conflicts,
        ):
            raise LotteryError(
                "当前专业分组名额配置在跨组互斥约束下无可行分配方案，请检查各组人数及导师上下限"
            )

    tickets: list[GeneratedTicket] = []
    allocations: dict[int, int] = {}
    extra_remaining: dict[int, int] = {}
    weight_map: dict[int, int] = {}

    for m in mentors:
        allocations[m.mentor_id] = m.min_students
        for _ in range(m.min_students):
            tickets.append(GeneratedTicket(mentor_id=m.mentor_id, ticket_type="BASE"))
        cap = m.max_students - m.min_students
        if cap > 0:
            extra_remaining[m.mentor_id] = cap
            scaled = int((m.weight * Decimal("10000")).to_integral_value())
            weight_map[m.mentor_id] = max(1, scaled)

    extra_needed = total_required - min_sum
    if extra_needed > 0:
        candidates = list(extra_remaining.keys())
        uniform_weights = len(set(weight_map[mid] for mid in candidates)) <= 1
        for _ in range(extra_needed):
            if not candidates:
                raise LotteryError("额外名额候选池提前耗尽，无法生成签池")

            if use_group_constraint:
                # 按分组（或无分组导师）去重试探一次，剪枝会导致分组无解的候选
                group_feasible: dict[str, bool] = {}
                eligible_indices: list[int] = []
                for idx, mid in enumerate(candidates):
                    g = group_by_mentor[mid]
                    if g:
                        if g not in group_feasible:
                            group_lower[g] += 1
                            ok = _can_complete_group_pool(
                                active_students,
                                total_required,
                                group_lower,
                                group_upper,
                                ungrouped_lower,
                                ungrouped_upper,
                                drawn_groups_by_s,
                                ungrouped_conflicts,
                            )
                            group_lower[g] -= 1
                            group_feasible[g] = ok
                        if group_feasible[g]:
                            eligible_indices.append(idx)
                    else:
                        ungrouped_lower[mid] += 1
                        ok = _can_complete_group_pool(
                            active_students,
                            total_required,
                            group_lower,
                            group_upper,
                            ungrouped_lower,
                            ungrouped_upper,
                            drawn_groups_by_s,
                            ungrouped_conflicts,
                        )
                        ungrouped_lower[mid] -= 1
                        if ok:
                            eligible_indices.append(idx)

                if not eligible_indices:
                    raise LotteryError("在专业分组互斥约束下无法继续补充额外名额，请检查各组上下限配置")

                if uniform_weights:
                    chosen_idx = eligible_indices[secrets.randbelow(len(eligible_indices))]
                else:
                    w_list = [weight_map[candidates[i]] for i in eligible_indices]
                    chosen_idx = eligible_indices[_pick_weighted_index(w_list)]
            else:
                if uniform_weights:
                    chosen_idx = secrets.randbelow(len(candidates))
                else:
                    w_list = [weight_map[mid] for mid in candidates]
                    chosen_idx = _pick_weighted_index(w_list)

            chosen_mid = candidates[chosen_idx]
            tickets.append(GeneratedTicket(mentor_id=chosen_mid, ticket_type="EXTRA"))
            allocations[chosen_mid] += 1
            extra_remaining[chosen_mid] -= 1
            if use_group_constraint:
                g = group_by_mentor[chosen_mid]
                if g:
                    group_lower[g] += 1
                else:
                    ungrouped_lower[chosen_mid] += 1
            if extra_remaining[chosen_mid] == 0:
                candidates[chosen_idx] = candidates[-1]
                candidates.pop()

    if len(tickets) != total_required:
        raise LotteryError("签池守恒校验失败：生成签数与需求签数不一致")

    if use_group_constraint:
        assert mentor_groups is not None and student_rem is not None
        if not check_remaining_feasibility(
            student_rem,
            allocations,
            drawn_pairs,
            enforce_group_mutex=True,
            mentor_groups=mentor_groups,
        ):
            raise LotteryError("签池最终分组可行性兜底校验未通过")

    return PoolGenerationResult(
        tickets=tickets,
        total_required=total_required,
        min_capacity_sum=min_sum,
        max_capacity_sum=max_sum,
        base_count=min_sum,
        extra_count=extra_needed,
        mentor_allocations=allocations,
    )


def validate_direction_feasibility(
    mentors: Sequence[MentorQuotaSpec],
    total_required: int,
    *,
    enforce_group_mutex: bool = False,
    mentor_groups: dict[int, str] | None = None,
    student_rem: dict[int, int] | None = None,
    drawn_pairs: set[tuple[int, int]] | None = None,
) -> tuple[bool, str]:
    """快速判定指定方向名额与分组配置是否存在可行签池及完满分配（不写入任何状态）。"""
    if total_required < 0:
        return False, "需求总次数不能为负数"
    if total_required > 0 and not mentors:
        return False, "尚未导入参与本方向的导师"
    min_sum = sum(m.min_students for m in mentors)
    max_sum = sum(m.max_students for m in mentors)
    for m in mentors:
        if m.min_students < 0 or m.max_students < m.min_students:
            return False, f"导师上下限非法（{m.min_students}~{m.max_students}）"
        if m.weight <= 0:
            return False, "导师抽签权重必须大于 0"
    if total_required < min_sum:
        return False, f"需求 {total_required} 小于保底名额之和 {min_sum}"
    if total_required > max_sum:
        return False, f"需求 {total_required} 大于最高名额之和 {max_sum}"
    if total_required == 0:
        return True, ""

    if enforce_group_mutex and mentor_groups is not None and student_rem is not None:
        active_students = [(s, d) for s, d in student_rem.items() if d > 0]
        if sum(d for _, d in active_students) != total_required:
            return False, "学生任务总次数与需求签数不一致"
        s_set = {s for s, _ in active_students}
        drawn_groups_by_s: dict[int, set[str]] = {}
        ungrouped_conflicts: set[tuple[int, int]] = set()
        if drawn_pairs:
            for s, mid in drawn_pairs:
                if s not in s_set:
                    continue
                g = (mentor_groups.get(mid) or "").strip()
                if g:
                    drawn_groups_by_s.setdefault(s, set()).add(g)
                else:
                    ungrouped_conflicts.add((s, mid))
        group_lower: dict[str, int] = {}
        group_upper: dict[str, int] = {}
        ungrouped_lower: dict[int, int] = {}
        ungrouped_upper: dict[int, int] = {}
        for m in mentors:
            g = (mentor_groups.get(m.mentor_id) or "").strip()
            if g:
                group_lower[g] = group_lower.get(g, 0) + m.min_students
                group_upper[g] = group_upper.get(g, 0) + m.max_students
            else:
                ungrouped_lower[m.mentor_id] = m.min_students
                ungrouped_upper[m.mentor_id] = m.max_students
        ok = _can_complete_group_pool(
            active_students,
            total_required,
            group_lower,
            group_upper,
            ungrouped_lower,
            ungrouped_upper,
            drawn_groups_by_s,
            ungrouped_conflicts,
        )
        if not ok:
            return False, "专业分组容量在跨组互斥约束下无可行分配方案"
    return True, ""


class _Dinic:
    """轻量级 Dinic 最大流实现，用于判定二部图带容量无重边完满匹配是否存在。"""

    def __init__(self, n: int):
        self.n = n
        self.graph: list[list[list[int]]] = [[] for _ in range(n)]

    def add_edge(self, u: int, v: int, cap: int) -> None:
        self.graph[u].append([v, cap, len(self.graph[v])])
        self.graph[v].append([u, 0, len(self.graph[u]) - 1])

    def max_flow(self, s: int, t: int) -> int:
        flow = 0
        INF = 10**9
        while True:
            level = [-1] * self.n
            level[s] = 0
            q = deque([s])
            while q:
                u = q.popleft()
                for v, cap, _ in self.graph[u]:
                    if cap > 0 and level[v] < 0:
                        level[v] = level[u] + 1
                        q.append(v)
            if level[t] < 0:
                break
            it = [0] * self.n

            def dfs(u: int, pushed: int) -> int:
                if u == t:
                    return pushed
                adj = self.graph[u]
                while it[u] < len(adj):
                    i = it[u]
                    v, cap, rev = adj[i]
                    if cap > 0 and level[v] == level[u] + 1:
                        tr = dfs(v, min(pushed, cap))
                        if tr > 0:
                            adj[i][1] -= tr
                            self.graph[v][rev][1] += tr
                            return tr
                    it[u] += 1
                return 0

            while True:
                pushed = dfs(s, INF)
                if pushed == 0:
                    break
                flow += pushed
        return flow


def check_remaining_feasibility(
    student_rem: dict[int, int],
    mentor_rem: dict[int, int],
    drawn_pairs: set[tuple[int, int]] | None = None,
    *,
    enforce_group_mutex: bool = False,
    mentor_groups: dict[int, str] | None = None,
) -> bool:
    """校验当前剩余抽签状态是否存在满足所有约束（不超额、不重复导师、可选跨专业分组互斥、清空签池）的完满分配。"""
    active_students = [(s, d) for s, d in student_rem.items() if d > 0]
    active_mentors = [(m, c) for m, c in mentor_rem.items() if c > 0]

    total_s = sum(d for _, d in active_students)
    total_m = sum(c for _, c in active_mentors)
    if total_s != total_m:
        return False
    if total_s == 0:
        return True

    # === 跨专业分组互斥精确最大流校验 ===
    if enforce_group_mutex and mentor_groups is not None:
        s_set = {s for s, _ in active_students}
        drawn_groups_by_s: dict[int, set[str]] = {}
        ungrouped_conflicts: set[tuple[int, int]] = set()
        if drawn_pairs:
            for s, m in drawn_pairs:
                if s not in s_set:
                    continue
                g = (mentor_groups.get(m) or "").strip()
                if g:
                    drawn_groups_by_s.setdefault(s, set()).add(g)
                else:
                    ungrouped_conflicts.add((s, m))

        group_caps: dict[str, int] = {}
        ungrouped_mentors: list[tuple[int, int]] = []
        for m, c in active_mentors:
            g = (mentor_groups.get(m) or "").strip()
            if g:
                group_caps[g] = group_caps.get(g, 0) + c
            else:
                ungrouped_mentors.append((m, c))

        groups_list = list(group_caps.items())
        num_s = len(active_students)
        num_g = len(groups_list)
        num_u = len(ungrouped_mentors)

        # 快速剪枝：每名活跃学生可连接的不同分组数 + 可连接的无分组导师数 >= d
        for s, d in active_students:
            used_g = drawn_groups_by_s.get(s, ())
            avail_g = sum(1 for g, _ in groups_list if g not in used_g)
            avail_u = sum(1 for m, _ in ungrouped_mentors if (s, m) not in ungrouped_conflicts)
            if avail_g + avail_u < d:
                return False

        # 等价类精确压缩：当无未分组导师时，按 (d, frozenset(used_groups)) 合并节点（100% 数学等价）
        if num_u == 0:
            class_counts: dict[tuple[int, frozenset[str]], int] = {}
            for s, d in active_students:
                key = (d, frozenset(drawn_groups_by_s.get(s, ())))
                class_counts[key] = class_counts.get(key, 0) + 1
            classes = list(class_counts.items())
            num_c = len(classes)
            src = 0
            c_off = 1
            g_off = c_off + num_c
            snk = g_off + num_g
            dinic = _Dinic(snk + 1)

            for i, ((d, _), cnt) in enumerate(classes):
                dinic.add_edge(src, c_off + i, cnt * d)
            for j, (_, cap) in enumerate(groups_list):
                dinic.add_edge(g_off + j, snk, cap)
            for i, ((_, used_f), cnt) in enumerate(classes):
                cu = c_off + i
                for j, (g, _) in enumerate(groups_list):
                    if g not in used_f:
                        dinic.add_edge(cu, g_off + j, cnt)
            return dinic.max_flow(src, snk) == total_s

        # Dinic 网络：SRC -> student(s) [d] -> group(g) [1] -> SNK [group_cap]
        src = 0
        s_off = 1
        g_off = s_off + num_s
        u_off = g_off + num_g
        snk = u_off + num_u
        dinic = _Dinic(snk + 1)

        for i, (_, d) in enumerate(active_students):
            dinic.add_edge(src, s_off + i, d)
        for j, (_, cap) in enumerate(groups_list):
            dinic.add_edge(g_off + j, snk, cap)
        for k, (_, cap) in enumerate(ungrouped_mentors):
            dinic.add_edge(u_off + k, snk, cap)

        for i, (s, _) in enumerate(active_students):
            su = s_off + i
            used_g = drawn_groups_by_s.get(s, ())
            for j, (g, _) in enumerate(groups_list):
                if g not in used_g:
                    dinic.add_edge(su, g_off + j, 1)
            for k, (m, _) in enumerate(ungrouped_mentors):
                if (s, m) not in ungrouped_conflicts:
                    dinic.add_edge(su, u_off + k, 1)

        return dinic.max_flow(src, snk) == total_s

    # 仅筛选与当前活跃学生和活跃导师有关的冲突边
    conflicts: set[tuple[int, int]] = set()
    if drawn_pairs:
        s_set = {s for s, _ in active_students}
        m_set = {m for m, _ in active_mentors}
        for s, m in drawn_pairs:
            if s in s_set and m in m_set:
                conflicts.add((s, m))

    # O(1) 充分条件快路径：单抽方向（水文/水电/港航/智能/通信）或单签方向（土木）无冲突时必然可行
    if not conflicts:
        if all(d <= 1 for _, d in active_students) or all(c <= 1 for _, c in active_mentors):
            return True

    # 快速必要条件剪枝
    num_s = len(active_students)
    num_m = len(active_mentors)
    s_conflicts: dict[int, int] = {}
    m_conflicts: dict[int, int] = {}
    for s, m in conflicts:
        s_conflicts[s] = s_conflicts.get(s, 0) + 1
        m_conflicts[m] = m_conflicts.get(m, 0) + 1

    for s, d in active_students:
        if d > num_m - s_conflicts.get(s, 0):
            return False
    for m, c in active_mentors:
        if c > num_s - m_conflicts.get(m, 0):
            return False

    # 通用精确判定：Dinic 最大流
    src = 0
    s_offset = 1
    m_offset = 1 + num_s
    snk = m_offset + num_m
    dinic = _Dinic(snk + 1)

    for i, (_, d) in enumerate(active_students):
        dinic.add_edge(src, s_offset + i, d)
    for j, (_, c) in enumerate(active_mentors):
        dinic.add_edge(m_offset + j, snk, c)
    for i, (s, _) in enumerate(active_students):
        su = s_offset + i
        for j, (m, _) in enumerate(active_mentors):
            if (s, m) not in conflicts:
                dinic.add_edge(su, m_offset + j, 1)

    return dinic.max_flow(src, snk) == total_s


def pick_ticket_for_student(
    student_id: int,
    available_tickets: Sequence[tuple[int, int]],  # [(ticket_id, mentor_id), ...]
    student_rem: dict[int, int],
    mentor_rem: dict[int, int],
    drawn_pairs: set[tuple[int, int]],
    known_safe_fast_path: bool = False,
    *,
    enforce_group_mutex: bool = False,
    mentor_groups: dict[int, str] | None = None,
) -> tuple[int, int]:
    """为指定学生从当前方向剩余签中等概率安全抽取一张签。

    保证：
    1. 不抽取该学生已抽中过的导师。
    2. 若开启 enforce_group_mutex，不抽取该学生已拥有导师所属相同非空专业分组的导师。
    3. 抽走该导师一张签后，剩余分配仍然存在可行解（防死锁）。
    4. 按合法导师所持剩余签数等概率抽取（即从剩余合法签列表中均匀随机取一张）。

    返回：(ticket_id, mentor_id)
    """
    if student_rem.get(student_id, 0) <= 0:
        raise LotteryError("该学生在本方向已无剩余抽签次数")
    if not available_tickets:
        raise LotteryError("当前方向签池已无剩余签")

    # === 跨专业分组互斥抽取路径 ===
    if enforce_group_mutex and mentor_groups is not None:
        my_groups = {
            (mentor_groups.get(m) or "").strip()
            for s, m in drawn_pairs
            if s == student_id
        } - {""}

        tickets_by_group: dict[str, list[tuple[int, int]]] = {}
        ungrouped_by_mentor: dict[int, list[tuple[int, int]]] = {}
        for tid, mid in available_tickets:
            if (student_id, mid) in drawn_pairs:
                continue
            g = (mentor_groups.get(mid) or "").strip()
            if g:
                if g in my_groups:
                    continue
                tickets_by_group.setdefault(g, []).append((tid, mid))
            else:
                ungrouped_by_mentor.setdefault(mid, []).append((tid, mid))

        if not tickets_by_group and not ungrouped_by_mentor:
            raise LotteryError("剩余签池中已无满足「不同专业分组」条件的候选导师")

        valid_tickets: list[tuple[int, int]] = []
        orig_s = student_rem[student_id]
        student_rem[student_id] = orig_s - 1
        try:
            # 同组等价类只需试探 1 次（最多 3 次 Dinic）
            for g, tlist in tickets_by_group.items():
                sample_mid = tlist[0][1]
                orig_m = mentor_rem.get(sample_mid, 0)
                if orig_m <= 0:
                    continue
                mentor_rem[sample_mid] = orig_m - 1
                pair = (student_id, sample_mid)
                added = pair not in drawn_pairs
                if added:
                    drawn_pairs.add(pair)
                ok = check_remaining_feasibility(
                    student_rem,
                    mentor_rem,
                    drawn_pairs,
                    enforce_group_mutex=True,
                    mentor_groups=mentor_groups,
                )
                if added:
                    drawn_pairs.remove(pair)
                mentor_rem[sample_mid] = orig_m
                if ok:
                    valid_tickets.extend(tlist)

            for mid, tlist in ungrouped_by_mentor.items():
                orig_m = mentor_rem.get(mid, 0)
                if orig_m <= 0:
                    continue
                mentor_rem[mid] = orig_m - 1
                pair = (student_id, mid)
                drawn_pairs.add(pair)
                ok = check_remaining_feasibility(
                    student_rem,
                    mentor_rem,
                    drawn_pairs,
                    enforce_group_mutex=True,
                    mentor_groups=mentor_groups,
                )
                drawn_pairs.remove(pair)
                mentor_rem[mid] = orig_m
                if ok:
                    valid_tickets.extend(tlist)
        finally:
            student_rem[student_id] = orig_s

        if not valid_tickets:
            raise LotteryError("当前专业分组互斥约束下已无可行剩余签，请联系管理员检查签池配置")
        return valid_tickets[secrets.randbelow(len(valid_tickets))]

    # 绝对安全快路径（调用方保证无活跃冲突边，或单抽方向/单签方向）
    if known_safe_fast_path:
        if not drawn_pairs:
            return available_tickets[secrets.randbelow(len(available_tickets))]
        # 仅需过滤掉当前学生已抽中过的导师（土木最多已抽 2 次，O(1) 级）
        eligible = [t for t in available_tickets if (student_id, t[1]) not in drawn_pairs]
        if not eligible:
            raise LotteryError("剩余签池中已无该学生未抽中过的导师")
        return eligible[secrets.randbelow(len(eligible))]

    # 按导师分组收集剩余签
    tickets_by_mentor: dict[int, list[tuple[int, int]]] = {}
    for tid, mid in available_tickets:
        if (student_id, mid) in drawn_pairs:
            continue
        tickets_by_mentor.setdefault(mid, []).append((tid, mid))

    if not tickets_by_mentor:
        raise LotteryError("剩余签池中已无该学生未抽中过的导师")

    # 判断是否处于绝对安全快路径：避免单抽/单签方向无意义循环做最大流
    fast_safe = False
    if all(d <= 1 for d in student_rem.values()):
        has_active_conflict = any(
            student_rem.get(s, 0) > 0 and mentor_rem.get(m, 0) > 0
            for s, m in drawn_pairs
        )
        if not has_active_conflict:
            fast_safe = True
    elif all(c <= 1 for c in mentor_rem.values()):
        has_active_conflict = any(
            student_rem.get(s, 0) > 0 and mentor_rem.get(m, 0) > 0
            for s, m in drawn_pairs
        )
        if not has_active_conflict:
            fast_safe = True

    if fast_safe:
        valid_tickets = [t for tlist in tickets_by_mentor.values() for t in tlist]
    else:
        valid_tickets = []
        orig_s = student_rem[student_id]
        student_rem[student_id] = orig_s - 1
        try:
            for mid, tlist in tickets_by_mentor.items():
                orig_m = mentor_rem.get(mid, 0)
                if orig_m <= 0:
                    continue
                mentor_rem[mid] = orig_m - 1
                pair = (student_id, mid)
                drawn_pairs.add(pair)
                ok = check_remaining_feasibility(student_rem, mentor_rem, drawn_pairs)
                drawn_pairs.remove(pair)
                mentor_rem[mid] = orig_m
                if ok:
                    valid_tickets.extend(tlist)
        finally:
            student_rem[student_id] = orig_s

    if not valid_tickets:
        raise LotteryError("当前分配约束下已无可行剩余签，请联系管理员检查签池配置")

    return valid_tickets[secrets.randbelow(len(valid_tickets))]


def summarize_distribution(mentor_counts: Iterable[int]) -> dict[int, int]:
    """统计指导人数分布（例如 {1: 134, 2: 90, 3: 31}）。"""
    dist: dict[int, int] = {}
    for c in mentor_counts:
        dist[c] = dist.get(c, 0) + 1
    return dict(sorted(dist.items()))
