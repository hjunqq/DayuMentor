"""10,000 轮离线完整抽签算法回归测试（V4 最终业务规则：5 专业 / 8 方向 / 192 学生 / 288 导师 / 484 抽签）。

特点：
1. 只读加载三份原始 Excel（绝不修改原文件、绝不在报告或日志中输出真实姓名），提取 288 名导师真实上下限与专业分组。
2. 轮换 6 种学生抽签顺序模式：
   - 模式0：学生一次性完成全部抽签
   - 模式1：不同学生交叉抽签
   - 模式2：学生只完成第一次抽签后暂退，后续波次再完成
   - 模式3：学生分多次登录完成抽签
   - 模式4：土木 3 次抽签的 2 名学生留到本方向最后参与
   - 模式5：5 专业 8 方向全局混合随机交错抽签
3. 每轮严格验证 192 生全部完成、484 组关系、所有签池清空、导师上下限、分布基准及土木/力学/环境跨组互斥与分组组合。
"""
from collections import Counter, defaultdict
from decimal import Decimal
import json
import math
from pathlib import Path
import secrets
import time

import openpyxl

from app.services.lottery_engine import (
    MentorQuotaSpec,
    generate_direction_pool,
    pick_ticket_for_student,
    select_extra_draw_students,
    summarize_distribution,
)

RAW_EXCELS = [
    Path(r"C:\Users\qhjun\Downloads\导师分配-水利类、电子信息类.xlsx"),
    Path(r"C:\Users\qhjun\Downloads\导师分配-力学、土木.xlsx"),
    Path(r"C:\Users\qhjun\Downloads\导师分配-环境.xlsx"),
]

SHEET_TO_DIR = {
    "水文": "水文",
    "水电": "水电",
    "港航": "港航",
    "智能": "人工智能",
    "人工智能": "人工智能",
    "通信": "通信",
    "土木": "土木",
    "力学": "力学",
    "环境": "环境",
}

EXPECTED_POOL = {
    "水文": (86, 12, 98),
    "水电": (93, 5, 98),
    "港航": (81, 17, 98),
    "人工智能": (21, 18, 39),
    "通信": (23, 16, 39),
    "土木": (32, 0, 32),
    "力学": (45, 1, 46),
    "环境": (18, 16, 34),
}

EXPECTED_DIST = {
    "水文": {1: 6, 2: 28, 3: 12},
    "水电": {1: 88, 2: 5},
    "港航": {1: 1, 2: 23, 3: 17},
    "人工智能": {1: 3, 2: 18},
    "通信": {1: 5, 2: 17},
    "土木": {1: 32},
    "力学": {3: 14, 4: 1},
    "环境": {1: 2, 2: 16},
}

MUTEX_DIRS = {"土木", "力学", "环境"}
EXPECTED_CIVIL_COMBOS = {
    ("1", "2"): 9,
    ("1", "3"): 3,
    ("2", "3"): 1,
    ("1", "2", "3"): 2,
}


def _chi_square_p_approx(chi2: float, df: int) -> float:
    if df <= 0 or chi2 <= 0:
        return 1.0
    k = float(df)
    z = ((chi2 / k) ** (1.0 / 3.0) - (1.0 - 2.0 / (9.0 * k))) / math.sqrt(2.0 / (9.0 * k))
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def _load_real_configs():
    """只读读取三份原始 Excel 的 (min, max, sub_group)，绝不提取或保存任何姓名。"""
    specs: dict[str, list[MentorQuotaSpec]] = {}
    groups_by_dir: dict[str, dict[int, str]] = {}
    mid = 1
    for path in RAW_EXCELS:
        assert path.exists(), f"缺少原始 Excel: {path}"
        wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
        for sname in wb.sheetnames:
            dir_key = SHEET_TO_DIR.get(sname.strip())
            if not dir_key:
                continue
            ws = wb[sname]
            rows = list(ws.iter_rows(values_only=True))
            headers = {str(x).strip(): i for i, x in enumerate(rows[0]) if x is not None}
            c_name = next(i for h, i in headers.items() if "姓名" in h)
            c_min = next(i for h, i in headers.items() if "最少" in h)
            c_max = next(i for h, i in headers.items() if "最多" in h)
            c_grp = next((i for h, i in headers.items() if "分组" in h), None)

            d_specs = specs.setdefault(dir_key, [])
            d_grps = groups_by_dir.setdefault(dir_key, {})
            for r in rows[1:]:
                if c_name >= len(r) or r[c_name] is None or str(r[c_name]).strip() == "":
                    continue
                mn = int(round(float(str(r[c_min]).strip())))
                mx = int(round(float(str(r[c_max]).strip())))
                sg = ""
                if c_grp is not None and c_grp < len(r) and r[c_grp] is not None:
                    raw_g = str(r[c_grp]).strip()
                    sg = str(int(float(raw_g))) if raw_g.replace(".", "", 1).isdigit() else raw_g
                d_specs.append(MentorQuotaSpec(mentor_id=mid, min_students=mn, max_students=mx, weight=Decimal("1")))
                if sg:
                    d_grps[mid] = sg
                mid += 1
        wb.close()
    return specs, groups_by_dir


def _build_order(
    student_rem: dict[int, int],
    mode: int,
    civil_extra: set[int] | None = None,
) -> list[int]:
    sids = list(student_rem.keys())

    def shuffle(lst: list[int]) -> list[int]:
        out = list(lst)
        for i in range(len(out) - 1, 0, -1):
            j = secrets.randbelow(i + 1)
            out[i], out[j] = out[j], out[i]
        return out

    if mode == 0:
        # 学生一次性完成本方向全部抽签
        order = []
        for s in shuffle(sids):
            order.extend([s] * student_rem[s])
        return order
    if mode == 1:
        # 随机交叉抽签
        return shuffle([s for s, req in student_rem.items() for _ in range(req)])
    if mode == 2:
        # 先每人抽 1 次暂时退出，剩余再抽
        wave1 = shuffle([s for s in sids if student_rem[s] >= 1])
        rest = shuffle([s for s, req in student_rem.items() for _ in range(max(0, req - 1))])
        return wave1 + rest
    if mode == 3:
        # 分多批登录（按余数波次推进）
        max_r = max(student_rem.values())
        order = []
        for w in range(1, max_r + 1):
            order.extend(shuffle([s for s in sids if student_rem[s] >= w]))
        return order
    if mode == 4 and civil_extra:
        # 土木 3 次抽签学生最后参与
        normal = shuffle([s for s, req in student_rem.items() if s not in civil_extra for _ in range(req)])
        special = shuffle([s for s in civil_extra for _ in range(student_rem[s])])
        return normal + special
    return shuffle([s for s, req in student_rem.items() for _ in range(req)])


def test_algorithm_10000_rounds():
    rounds = 10000
    specs, groups_by_dir = _load_real_configs()

    assert sum(len(v) for v in specs.values()) == 288
    assert len(specs["水文"]) == 46
    assert len(specs["水电"]) == 93
    assert len(specs["港航"]) == 41
    assert len(specs["人工智能"]) == 21
    assert len(specs["通信"]) == 22
    assert len(specs["土木"]) == 32
    assert len(specs["力学"]) == 15
    assert len(specs["环境"]) == 18

    water_students = list(range(1, 99))      # 98人
    ee_students = list(range(99, 138))       # 39人
    civil_students = list(range(138, 153))   # 15人
    mech_students = list(range(153, 176))    # 23人
    env_students = list(range(176, 193))     # 17人
    assert len(water_students) + len(ee_students) + len(civil_students) + len(mech_students) + len(env_students) == 192

    extra_hit_counts: dict[str, Counter[int]] = {k: Counter() for k in specs}
    civil_three_draw_hits: Counter[int] = Counter()
    mech_group_16_hits: Counter[str] = Counter()
    mode_counts: Counter[int] = Counter()

    t0 = time.perf_counter()
    for r_idx in range(rounds):
        mode = r_idx % 6
        mode_counts[mode] += 1

        civil_extra_students = set(select_extra_draw_students(civil_students, 2))
        assert len(civil_extra_students) == 2
        for sid in civil_extra_students:
            civil_three_draw_hits[sid] += 1

        dir_students: dict[str, dict[int, int]] = {
            "水文": {s: 1 for s in water_students},
            "水电": {s: 1 for s in water_students},
            "港航": {s: 1 for s in water_students},
            "人工智能": {s: 1 for s in ee_students},
            "通信": {s: 1 for s in ee_students},
            "土木": {s: (3 if s in civil_extra_students else 2) for s in civil_students},
            "力学": {s: 2 for s in mech_students},
            "环境": {s: 2 for s in env_students},
        }

        all_relations: list[tuple[int, int, str]] = []
        all_mentor_final_counts: dict[int, int] = {}
        student_dirs: dict[int, list[str]] = defaultdict(list)

        # 生成全部 8 个方向签池
        dir_states = {}
        for dir_key, m_specs in specs.items():
            s_rem = dict(dir_students[dir_key])
            total_req = sum(s_rem.values())
            is_mutex = dir_key in MUTEX_DIRS
            mg = groups_by_dir.get(dir_key, {})
            pool = generate_direction_pool(
                m_specs,
                total_req,
                enforce_group_mutex=is_mutex,
                mentor_groups=mg if is_mutex else None,
                student_rem=s_rem if is_mutex else None,
            )
            exp_base, exp_extra, exp_total = EXPECTED_POOL[dir_key]
            assert (pool.base_count, pool.extra_count, pool.total_required) == (exp_base, exp_extra, exp_total)
            assert len(pool.tickets) == exp_total

            for tk in pool.tickets:
                if tk.ticket_type == "EXTRA":
                    extra_hit_counts[dir_key][tk.mentor_id] += 1

            # 验证分组签池约束基准
            if dir_key == "环境":
                g_totals = Counter(mg[tk.mentor_id] for tk in pool.tickets)
                assert g_totals == {"1": 17, "2": 17}, f"环境分组签数异常: {g_totals}"
            elif dir_key == "力学":
                g_totals = Counter(mg[tk.mentor_id] for tk in pool.tickets)
                assert sorted(g_totals.values()) == [15, 15, 16], f"力学分组签数异常: {g_totals}"
                for g, v in g_totals.items():
                    if v == 16:
                        mech_group_16_hits[g] += 1

            dir_states[dir_key] = {
                "tickets": [(i + 1, tk.mentor_id) for i, tk in enumerate(pool.tickets)],
                "s_rem": s_rem,
                "m_rem": dict(pool.mentor_allocations),
                "drawn": set(),
                "assigned": Counter(),
                "stu_groups": defaultdict(set),
                "is_mutex": is_mutex,
                "mg": mg,
                "safe_fast": (not is_mutex) and (
                    all(req <= 1 for req in s_rem.values()) or all(c <= 1 for c in pool.mentor_allocations.values())
                ),
            }

        # 执行抽取：模式 5 采用 5 专业 8 方向全局混合随机交错，其余模式按方向执行指定顺序
        if mode == 5:
            global_jobs = [
                (dir_key, sid)
                for dir_key, st in dir_states.items()
                for sid, req in st["s_rem"].items()
                for _ in range(req)
            ]
            for i in range(len(global_jobs) - 1, 0, -1):
                j = secrets.randbelow(i + 1)
                global_jobs[i], global_jobs[j] = global_jobs[j], global_jobs[i]
            for dir_key, sid in global_jobs:
                st = dir_states[dir_key]
                tid, mid = pick_ticket_for_student(
                    sid,
                    st["tickets"],
                    st["s_rem"],
                    st["m_rem"],
                    st["drawn"],
                    known_safe_fast_path=st["safe_fast"],
                    enforce_group_mutex=st["is_mutex"],
                    mentor_groups=st["mg"] if st["is_mutex"] else None,
                )
                idx = next(k for k, item in enumerate(st["tickets"]) if item[0] == tid)
                st["tickets"][idx] = st["tickets"][-1]
                st["tickets"].pop()
                st["s_rem"][sid] -= 1
                st["m_rem"][mid] -= 1
                st["drawn"].add((sid, mid))
                st["assigned"][mid] += 1
                if st["is_mutex"]:
                    g = st["mg"][mid]
                    assert g not in st["stu_groups"][sid], f"{dir_key} 同组冲突"
                    st["stu_groups"][sid].add(g)
                all_relations.append((sid, mid, dir_key))
                student_dirs[sid].append(dir_key)
        else:
            for dir_key, st in dir_states.items():
                order = _build_order(st["s_rem"], mode, civil_extra_students if dir_key == "土木" else None)
                for sid in order:
                    tid, mid = pick_ticket_for_student(
                        sid,
                        st["tickets"],
                        st["s_rem"],
                        st["m_rem"],
                        st["drawn"],
                        known_safe_fast_path=st["safe_fast"],
                        enforce_group_mutex=st["is_mutex"],
                        mentor_groups=st["mg"] if st["is_mutex"] else None,
                    )
                    idx = next(k for k, item in enumerate(st["tickets"]) if item[0] == tid)
                    st["tickets"][idx] = st["tickets"][-1]
                    st["tickets"].pop()
                    st["s_rem"][sid] -= 1
                    st["m_rem"][mid] -= 1
                    st["drawn"].add((sid, mid))
                    st["assigned"][mid] += 1
                    if st["is_mutex"]:
                        g = st["mg"][mid]
                        assert g not in st["stu_groups"][sid], f"{dir_key} 同组冲突"
                        st["stu_groups"][sid].add(g)
                    all_relations.append((sid, mid, dir_key))
                    student_dirs[sid].append(dir_key)

        # 逐方向核验清空、上下限、分布及分组组合基准
        for dir_key, m_specs in specs.items():
            st = dir_states[dir_key]
            exp_total = EXPECTED_POOL[dir_key][2]
            assert len(st["tickets"]) == 0
            assert all(v == 0 for v in st["s_rem"].values())
            assert all(v == 0 for v in st["m_rem"].values())
            assert len(st["drawn"]) == exp_total
            for m in m_specs:
                cnt = st["assigned"][m.mentor_id]
                assert m.min_students <= cnt <= m.max_students
                all_mentor_final_counts[m.mentor_id] = cnt
            dist = summarize_distribution(st["assigned"][m.mentor_id] for m in m_specs)
            assert dist == EXPECTED_DIST[dir_key], f"{dir_key} 分布不符: {dist}"

            if dir_key == "土木":
                combos = Counter(tuple(sorted(gs)) for gs in st["stu_groups"].values())
                assert dict(combos) == EXPECTED_CIVIL_COMBOS, f"土木分组组合不符: {combos}"
            elif dir_key == "力学":
                combos = Counter(tuple(sorted(gs)) for gs in st["stu_groups"].values())
                assert sorted(combos.values()) == [7, 8, 8], f"力学分组组合不符: {combos}"
            elif dir_key == "环境":
                combos = Counter(tuple(sorted(gs)) for gs in st["stu_groups"].values())
                assert dict(combos) == {("1", "2"): 17}, f"环境分组组合不符: {combos}"
                for g in ("1", "2"):
                    g_dist = summarize_distribution(
                        st["assigned"][m.mentor_id] for m in m_specs if st["mg"][m.mentor_id] == g
                    )
                    assert g_dist == {1: 1, 2: 8}, f"环境组{g}分布不符: {g_dist}"

        # 整轮全局核验
        assert len(all_relations) == 484
        assert len({(s, m) for s, m, _ in all_relations}) == 484
        assert len(all_mentor_final_counts) == 288
        global_dist = summarize_distribution(all_mentor_final_counts.values())
        assert global_dist == {1: 137, 2: 107, 3: 43, 4: 1}, f"全局分布不符: {global_dist}"

        for s in water_students:
            assert sorted(student_dirs[s]) == sorted(["水文", "水电", "港航"])
        for s in ee_students:
            assert sorted(student_dirs[s]) == sorted(["人工智能", "通信"])
        assert Counter(len(student_dirs[s]) for s in civil_students) == {2: 13, 3: 2}
        for s in mech_students:
            assert student_dirs[s] == ["力学", "力学"]
        for s in env_students:
            assert student_dirs[s] == ["环境", "环境"]

    elapsed = time.perf_counter() - t0

    report = {
        "version": "V4-final",
        "rounds": rounds,
        "elapsed_seconds": round(elapsed, 2),
        "students": 192,
        "mentors": 288,
        "total_draws": 484,
        "order_modes": dict(sorted(mode_counts.items())),
        "all_invariants_passed": True,
        "global_distribution": {1: 137, 2: 107, 3: 43, 4: 1},
        "directions": {},
        "civil_extra_draw_fairness": {},
        "mechanics_group_16_distribution": dict(sorted(mech_group_16_hits.items())),
    }

    for dir_key, m_specs in specs.items():
        eligible = [m.mentor_id for m in m_specs if m.max_students > m.min_students]
        fixed = [m.mentor_id for m in m_specs if m.max_students == m.min_students]
        for mid in fixed:
            assert extra_hit_counts[dir_key][mid] == 0
        if eligible:
            exp_r = EXPECTED_POOL[dir_key][1]
            exp_prob = exp_r / len(eligible)
            exp_hits = rounds * exp_prob
            hits = [extra_hit_counts[dir_key][mid] for mid in eligible]
            probs = [h / rounds for h in hits]
            max_dev = max(abs(p - exp_prob) for p in probs)
            chi2 = sum(((h - exp_hits) ** 2) / exp_hits for h in hits)
            assert max_dev < 0.03, f"{dir_key} 最大频率偏差过高: {max_dev:.4f}"
            report["directions"][dir_key] = {
                "mentor_count": len(m_specs),
                "eligible_extra_mentors": len(eligible),
                "expected_extra_prob": round(exp_prob, 4),
                "min_observed_prob": round(min(probs), 4),
                "max_observed_prob": round(max(probs), 4),
                "max_abs_deviation": round(max_dev, 4),
                "chi2_ref": round(chi2, 2),
                "df": len(eligible) - 1,
                "p_value_approx": round(_chi_square_p_approx(chi2, len(eligible) - 1), 4),
            }
        else:
            report["directions"][dir_key] = {
                "mentor_count": len(m_specs),
                "eligible_extra_mentors": 0,
                "expected_extra_prob": 0.0,
                "note": "所有导师 min=max，无额外名额",
            }

    civil_exp_prob = 2.0 / 15.0
    civil_probs = [civil_three_draw_hits[s] / rounds for s in civil_students]
    civil_max_dev = max(abs(p - civil_exp_prob) for p in civil_probs)
    civil_exp_hits = rounds * civil_exp_prob
    civil_chi2 = sum(((civil_three_draw_hits[s] - civil_exp_hits) ** 2) / civil_exp_hits for s in civil_students)
    assert civil_max_dev < 0.02
    report["civil_extra_draw_fairness"] = {
        "students": 15,
        "expected_prob": round(civil_exp_prob, 4),
        "min_observed_prob": round(min(civil_probs), 4),
        "max_observed_prob": round(max(civil_probs), 4),
        "max_abs_deviation": round(civil_max_dev, 4),
        "chi2_ref": round(civil_chi2, 2),
        "df": 14,
        "p_value_approx": round(_chi_square_p_approx(civil_chi2, 14), 4),
    }

    out_path = Path(__file__).parent / "algorithm_10k_report.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[V4 10000轮算法测试通过] 耗时 {elapsed:.2f}s\n" + json.dumps(report, ensure_ascii=False, indent=2))
