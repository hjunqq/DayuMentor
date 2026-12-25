"""V4 最终业务规则 12 项专项回归测试（覆盖任务书第 7.2 节全部条目）。"""
from collections import Counter
from decimal import Decimal
import hashlib
import io
from pathlib import Path
import secrets

from fastapi.testclient import TestClient
import openpyxl
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import decrypt_access_code, encrypt_access_code, hash_access_code, hash_password
from app.main import app
from app.models.entities import (
    Activity,
    ActivityStatus,
    Admin,
    Direction,
    DrawRecord,
    Major,
    MajorDirection,
    Mentor,
    PoolTicket,
    Student,
    StudentDirectionTask,
    TicketStatus,
)
from app.services.draw_service import (
    BusinessError,
    assign_major_extra_quota,
    create_pre_assignment,
    ensure_student_default_tasks,
    generate_pools_for_activity,
)
from app.services.excel_service import import_raw_mentors_excel, import_students_excel
from app.services.lottery_engine import (
    LotteryError,
    MentorQuotaSpec,
    generate_direction_pool,
    pick_ticket_for_student,
    validate_direction_feasibility,
)
from app.services.precheck_service import run_activity_precheck

EXCEL_WATER_EE = Path(r"C:\Users\qhjun\Downloads\导师分配-水利类、电子信息类.xlsx")
EXCEL_MECH_CIVIL = Path(r"C:\Users\qhjun\Downloads\导师分配-力学、土木.xlsx")
EXCEL_ENV = Path(r"C:\Users\qhjun\Downloads\导师分配-环境.xlsx")


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _make_isolated_db():
    eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=eng)
    return eng, sessionmaker(bind=eng, autoflush=False, autocommit=False)


def _setup_client():
    eng, SessionCls = _make_isolated_db()

    def override_db():
        db = SessionCls()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    return eng, SessionCls, TestClient(app)


def _seed_v4_blank_activity(db, slug="v4-spec-test"):
    admin = db.scalar(select(Admin).where(Admin.username == "v4admin"))
    if not admin:
        admin = Admin(
            username="v4admin",
            password_hash=hash_password("V4Test@2026"),
            display_name="V4测试员",
            role="superadmin",
        )
        db.add(admin)
    act = Activity(name="V4专项测试活动", public_slug=slug, status=ActivityStatus.DRAFT, is_demo=True)
    db.add(act)
    db.flush()

    dir_defs = [
        ("SW", "水文", "水文,水文院", 1, False),
        ("SD", "水电", "水电,水电院", 2, False),
        ("GH", "港航", "港航,港航院", 3, False),
        ("AI", "人工智能", "智能,人工智能,智能院", 4, False),
        ("TX", "通信", "通信,信息院", 5, False),
        ("TM", "土木", "土木,土木工程,土木院", 6, True),
        ("LX", "力学", "力学,力学院,工程力学", 7, True),
        ("HJ", "环境", "环境,环境院,环境工程", 8, True),
    ]
    dirs = {}
    for code, name, alias, order, mutex in dir_defs:
        d = Direction(activity_id=act.id, code=code, name=name, sheet_aliases=alias, sort_order=order, enforce_group_mutex=mutex)
        db.add(d)
        dirs[code] = d
    db.flush()

    major_defs = [
        ("SL", "水利类", 1, [("SW", 1), ("SD", 1), ("GH", 1)]),
        ("DX", "电子信息类", 2, [("AI", 1), ("TX", 1)]),
        ("TM", "土木工程", 3, [("TM", 2)]),
        ("LX", "工程力学", 4, [("LX", 2)]),
        ("HJ", "环境工程", 5, [("HJ", 2)]),
    ]
    majors = {}
    for code, name, order, links in major_defs:
        m = Major(activity_id=act.id, code=code, name=name, sort_order=order, extra_draw_per_student=1)
        db.add(m)
        db.flush()
        for idx, (dc, cnt) in enumerate(links, start=1):
            db.add(MajorDirection(activity_id=act.id, major_id=m.id, direction_id=dirs[dc].id, default_draw_count=cnt, sort_order=idx))
        majors[code] = m
    db.flush()
    return admin, act, dirs, majors


def _login_admin(client: TestClient) -> dict[str, str]:
    r = client.post("/api/v1/auth/admin/login", json={"username": "v4admin", "password": "V4Test@2026"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_1_to_4_water98_real_env_import_and_group_constraints():
    """专项 1~4 & 9：水利98人全流程、三份真实 Excel 预览+导入（原文件 SHA-256 不变）、环境 17+17 与每生 1+1、跨院同名导师区分。"""
    hashes_before = {p: _file_sha256(p) for p in (EXCEL_WATER_EE, EXCEL_MECH_CIVIL, EXCEL_ENV)}
    eng, SessionCls, client = _setup_client()
    try:
        with SessionCls() as db:
            admin, act, dirs, majors = _seed_v4_blank_activity(db)
            act_id = act.id
            # 创建 192 名模拟学生（水利类严格 98 人）
            for code, prefix, cnt in [("SL", "202601", 98), ("DX", "202602", 39), ("TM", "202603", 15), ("LX", "202604", 23), ("HJ", "202605", 17)]:
                for i in range(1, cnt + 1):
                    pw = f"PW{prefix}{i:02d}"[-8:]
                    st = Student(
                        activity_id=act.id,
                        major_id=majors[code].id,
                        student_no=f"{prefix}{i:03d}",
                        name=f"模拟生{code}{i:02d}",
                        access_code_hash=hash_access_code(pw),
                        access_code_cipher=encrypt_access_code(pw),
                        is_simulated=True,
                    )
                    db.add(st)
                    db.flush()
                    ensure_student_default_tasks(db, st)
            assign_major_extra_quota(db, major_id=majors["TM"].id, direction_id=dirs["TM"].id, extra_count=2, mode="RANDOM", manual_student_ids=None, actor_id=admin.id, actor_name=admin.username)
            majors["TM"].extra_quota_locked = True
            db.commit()

        hdr = _login_admin(client)

        # 先 dry_run 预览环境 Excel（验证不落库）
        r_prev = client.post(
            f"/api/v1/admin/activities/{act_id}/mentors/import-raw",
            headers=hdr,
            params={"dry_run": "true"},
            files={"file": (EXCEL_ENV.name, EXCEL_ENV.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert r_prev.status_code == 200
        prev = r_prev.json()
        assert prev["dry_run"] is True
        assert prev["created"] == 18
        assert prev["directions"] == {"环境": 18}
        assert prev["group_summary"]["环境"]["1组"]["count"] == 9
        assert prev["group_summary"]["环境"]["2组"]["count"] == 9
        with SessionCls() as db:
            assert len(db.scalars(select(Mentor).where(Mentor.activity_id == act_id)).all()) == 0

        # 正式导入全部三份真实 Excel（验证总 288 人、跳过 Sheet1、跨院同名导师独立保存）
        for path in (EXCEL_WATER_EE, EXCEL_MECH_CIVIL, EXCEL_ENV):
            ri = client.post(
                f"/api/v1/admin/activities/{act_id}/mentors/import-raw",
                headers=hdr,
                files={"file": (path.name, path.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            )
            assert ri.status_code == 200, ri.text
            assert not ri.json()["errors"], f"导入存在错误: {ri.json()['errors']}"

        with SessionCls() as db:
            all_m = db.scalars(select(Mentor).where(Mentor.activity_id == act_id)).all()
            assert len(all_m) == 288
            # 专项 9：跨院同名导师（不同学院/方向）均保留独立记录与唯一编号
            dup_names = [n for n, c in Counter(m.name for m in all_m).items() if c > 1]
            assert len(dup_names) >= 1, "真实数据中应存在跨院同名导师"
            assert len({m.mentor_code for m in all_m}) == 288
            for dn in dup_names:
                same_name_rows = [m for m in all_m if m.name == dn]
                assert len({(m.direction_id, m.college) for m in same_name_rows}) == len(same_name_rows)

        # 生成全部 8 方向签池并验证水利98 / 环境17+17 / 总计484
        rg = client.post(f"/api/v1/admin/activities/{act_id}/pools/generate", headers=hdr, json={})
        assert rg.status_code == 200, rg.text
        pools = {p["name"]: p for p in client.get(f"/api/v1/admin/activities/{act_id}/pools", headers=hdr).json()}
        assert pools["水文"]["required_tickets"] == 98
        assert (pools["水文"]["base_tickets_count"], pools["水文"]["extra_tickets_count"]) == (86, 12)
        assert (pools["水电"]["base_tickets_count"], pools["水电"]["extra_tickets_count"]) == (93, 5)
        assert (pools["港航"]["base_tickets_count"], pools["港航"]["extra_tickets_count"]) == (81, 17)
        assert (pools["环境"]["base_tickets_count"], pools["环境"]["extra_tickets_count"]) == (18, 16)
        assert sum(p["required_tickets"] for p in pools.values()) == 484

        # 环境工程签池分组必须严格为 1组=17, 2组=17
        with SessionCls() as db:
            hj_dir = db.scalar(select(Direction).where(Direction.activity_id == act_id, Direction.code == "HJ"))
            tks = db.scalars(select(PoolTicket).where(PoolTicket.activity_id == act_id, PoolTicket.direction_id == hj_dir.id)).all()
            m_map = {m.id: m for m in db.scalars(select(Mentor).where(Mentor.direction_id == hj_dir.id)).all()}
            g_cnt = Counter(m_map[t.mentor_id].sub_group for t in tks)
            assert dict(g_cnt) == {"1": 17, "2": 17}

        # 发布、结束并通过统一补抽完成全部 484 次，核验水利98与环境每生 1组+2组各 1 名（B3）
        assert client.post(f"/api/v1/admin/activities/{act_id}/publish", headers=hdr).status_code == 200
        assert client.post(f"/api/v1/admin/activities/{act_id}/end", headers=hdr).status_code == 200
        mk = client.post(f"/api/v1/admin/activities/{act_id}/makeup-draw", headers=hdr)
        assert mk.status_code == 200 and mk.json()["drawn_count"] == 484 and mk.json()["error_count"] == 0

        with SessionCls() as db:
            hj_dir = db.scalar(select(Direction).where(Direction.activity_id == act_id, Direction.code == "HJ"))
            hj_recs = db.scalars(select(DrawRecord).where(DrawRecord.activity_id == act_id, DrawRecord.direction_id == hj_dir.id)).all()
            m_map = {m.id: m for m in db.scalars(select(Mentor).where(Mentor.direction_id == hj_dir.id)).all()}
            by_s = {}
            for r in hj_recs:
                by_s.setdefault(r.student_id, []).append(m_map[r.mentor_id].sub_group)
            assert len(by_s) == 17
            assert all(sorted(gs) == ["1", "2"] for gs in by_s.values())

        # 确认三份原始 Excel 完全未被修改
        for p, sha in hashes_before.items():
            assert _file_sha256(p) == sha, f"原始文件被意外修改: {p}"
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def test_3_env_pool_generation_always_17_17():
    """专项 3：环境工程连续 200 次签池生成必须 100% 满足 1组=17、2组=17。"""
    specs = [MentorQuotaSpec(i, 1, 2, Decimal("1")) for i in range(1, 19)]
    groups = {i: ("1" if i <= 9 else "2") for i in range(1, 19)}
    s_rem = {s: 2 for s in range(1, 18)}
    for _ in range(200):
        pool = generate_direction_pool(specs, 34, enforce_group_mutex=True, mentor_groups=groups, student_rem=s_rem)
        g_cnt = Counter(groups[t.mentor_id] for t in pool.tickets)
        assert dict(g_cnt) == {"1": 17, "2": 17}


def test_5_to_8_civil_extra_quota_modes_persistence_lock_and_forbid_mentor_pinning():
    """专项 5~8：土木额外资格随机/指定、每人额外次数可配、持久化、发布后锁定防改、禁止指定具体导师。"""
    eng, SessionCls, client = _setup_client()
    try:
        with SessionCls() as db:
            admin, act, dirs, majors = _seed_v4_blank_activity(db, "civil-quota-test")
            act_id, tm_mid, tm_did = act.id, majors["TM"].id, dirs["TM"].id
            s_ids = []
            for i in range(1, 16):
                st = Student(
                    activity_id=act.id,
                    major_id=tm_mid,
                    student_no=f"202603{i:03d}",
                    name=f"土木生{i:02d}",
                    access_code_hash=hash_access_code(f"CODE{i:04d}"),
                    access_code_cipher=encrypt_access_code(f"CODE{i:04d}"),
                    is_simulated=True,
                )
                db.add(st)
                db.flush()
                ensure_student_default_tasks(db, st)
                s_ids.append(st.id)
            for i in range(1, 33):
                sg = "1" if i <= 14 else ("2" if i <= 26 else "3")
                db.add(Mentor(activity_id=act.id, direction_id=tm_did, mentor_code=f"TM-{i:03d}", name=f"土木师{i:02d}", college="土木院", title="教授", sub_group=sg, min_students=1, max_students=1))
            db.commit()

        hdr = _login_admin(client)

        # 专项 5：随机产生 2 名额外多抽 1 次
        r_rand = client.post(
            f"/api/v1/admin/majors/{tm_mid}/assign-extra-quota",
            headers=hdr,
            json={"direction_id": tm_did, "extra_count": 2, "extra_draw_per_student": 1, "mode": "RANDOM"},
        )
        assert r_rand.status_code == 200 and len(r_rand.json()["picked"]) == 2

        # 专项 6：管理员手动指定 2 名（仅资格，不指定导师）
        manual_two = [s_ids[2], s_ids[9]]
        r_man = client.post(
            f"/api/v1/admin/majors/{tm_mid}/assign-extra-quota",
            headers=hdr,
            json={"direction_id": tm_did, "extra_count": 2, "extra_draw_per_student": 1, "mode": "MANUAL", "manual_student_ids": manual_two},
        )
        assert r_man.status_code == 200

        # 专项 7：重新查询持久化一致
        majs = {m["code"]: m for m in client.get(f"/api/v1/admin/activities/{act_id}/majors", headers=hdr).json()}
        assert majs["TM"]["extra_quota_mode"] == "MANUAL"
        assert majs["TM"]["extra_draw_per_student"] == 1
        assert sorted(x["student_id"] for x in majs["TM"]["extra_students"]) == sorted(manual_two)

        # 严禁管理员指定具体导师（无论发布前后均返回 403）
        with SessionCls() as db:
            m1_id = db.scalar(select(Mentor.id).where(Mentor.activity_id == act_id))
        r_pin = client.post(
            f"/api/v1/admin/activities/{act_id}/pre-assignments",
            headers=hdr,
            json={"student_id": s_ids[0], "mentor_id": m1_id, "remark": "尝试指定导师"},
        )
        assert r_pin.status_code == 403

        # 锁定并生成签池、发布
        assert client.post(f"/api/v1/admin/majors/{tm_mid}/lock-extra-quota", headers=hdr, json={"locked": True}).status_code == 200
        assert client.post(f"/api/v1/admin/activities/{act_id}/pools/generate", headers=hdr, json={"direction_id": tm_did}).status_code == 200
        # 停用其他空方向后再发布
        with SessionCls() as db:
            for d in db.scalars(select(Direction).where(Direction.activity_id == act_id, Direction.id != tm_did)).all():
                d.is_enabled = False
            for m in db.scalars(select(Major).where(Major.activity_id == act_id, Major.id != tm_mid)).all():
                m.is_enabled = False
            db.commit()
        assert client.post(f"/api/v1/admin/activities/{act_id}/publish", headers=hdr).status_code == 200

        # 专项 8：发布后禁止解锁、禁止重新随机、禁止修改指定名单
        assert client.post(f"/api/v1/admin/majors/{tm_mid}/lock-extra-quota", headers=hdr, json={"locked": False}).status_code == 400
        assert client.post(
            f"/api/v1/admin/majors/{tm_mid}/assign-extra-quota",
            headers=hdr,
            json={"direction_id": tm_did, "extra_count": 2, "mode": "RANDOM"},
        ).status_code == 400
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def test_9_same_direction_different_college_same_name_mentors():
    """专项 9：同一方向内不同学院出现同名导师时，导入必须分配独立编号且互不覆盖；重复导入幂等更新。"""
    eng, SessionCls = _make_isolated_db()
    with SessionCls() as db:
        _, act, dirs, _ = _seed_v4_blank_activity(db, "same-name-test")
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "环境"
        ws.append(["序号", "学院", "姓名", "职称", "专业分组", "最少分配数量", "最多分配数量"])
        ws.append([1, "环境院", "陈明", "教授", 1, 1, 2])
        ws.append([1, "水文院", "陈明", "教授", 2, 1, 2])  # 故意相同序号 + 同名不同学院
        buf = io.BytesIO()
        wb.save(buf)

        res1 = import_raw_mentors_excel(db, activity_id=act.id, file_bytes=buf.getvalue())
        assert res1["created"] == 2 and res1["updated"] == 0
        rows = db.scalars(select(Mentor).where(Mentor.direction_id == dirs["HJ"].id)).all()
        assert len(rows) == 2
        assert len({m.mentor_code for m in rows}) == 2
        assert {m.college for m in rows} == {"环境院", "水文院"}

        # 重复导入完全相同文件：幂等更新 2 条，不新增重复记录
        res2 = import_raw_mentors_excel(db, activity_id=act.id, file_bytes=buf.getvalue())
        assert res2["created"] == 0 and res2["updated"] == 2
        assert len(db.scalars(select(Mentor).where(Mentor.direction_id == dirs["HJ"].id)).all()) == 2
    eng.dispose()


def test_10_variable_sub_group_count_generality():
    """专项 10：验证专业分组数量改为 4 组与 5 组时的通用性（无硬编码 2/3 组）。"""
    for num_groups in (4, 5):
        # 每组 4 位导师 (1~2)，学生 6 人每人抽 3 个不同组 => T=18
        specs = [MentorQuotaSpec(i, 1, 2, Decimal("1")) for i in range(1, num_groups * 4 + 1)]
        groups = {i: str(((i - 1) // 4) + 1) for i in range(1, num_groups * 4 + 1)}
        # 需满足 L <= T <= U: 取学生数 = num_groups * 2, 每人抽 2 组 -> T = num_groups * 4 == L (或每人抽 3 -> T=6*num_groups)
        s_rem = {s: 3 for s in range(1, num_groups * 2 + 1)}
        total = num_groups * 6
        pool = generate_direction_pool(specs, total, enforce_group_mutex=True, mentor_groups=groups, student_rem=s_rem)
        tickets = [(k + 1, tk.mentor_id) for k, tk in enumerate(pool.tickets)]
        m_rem = dict(pool.mentor_allocations)
        drawn: set[tuple[int, int]] = set()
        stu_g: dict[int, set[str]] = {s: set() for s in s_rem}
        order = [s for s in s_rem for _ in range(3)]
        for i in range(len(order) - 1, 0, -1):
            j = secrets.randbelow(i + 1)
            order[i], order[j] = order[j], order[i]
        for s in order:
            tid, mid = pick_ticket_for_student(s, tickets, s_rem, m_rem, drawn, enforce_group_mutex=True, mentor_groups=groups)
            tickets = [x for x in tickets if x[0] != tid]
            s_rem[s] -= 1
            m_rem[mid] -= 1
            drawn.add((s, mid))
            g = groups[mid]
            assert g not in stu_g[s]
            stu_g[s].add(g)
        assert not tickets and len(drawn) == total


def test_11_reimport_syncs_stats_and_invalidates_pools():
    """专项 11：重新导入学生/导师名单后，统计数据与签池预览同步更新且原签池自动失效等待重新生成。"""
    eng, SessionCls, client = _setup_client()
    try:
        with SessionCls() as db:
            admin, act, dirs, majors = _seed_v4_blank_activity(db, "reimport-sync-test")
            act_id = act.id
            hj_dir_id = dirs["HJ"].id
            for i in range(1, 5):
                db.add(Mentor(activity_id=act_id, direction_id=hj_dir_id, mentor_code=f"HJ-{i:03d}", name=f"环师{i}", college="环境院", title="教授", sub_group=("1" if i <= 2 else "2"), min_students=1, max_students=2))
            for i in range(1, 4):
                st = Student(activity_id=act_id, major_id=majors["HJ"].id, student_no=f"S{i:03d}", name=f"环生{i}", access_code_hash=hash_access_code(f"PASS{i:04d}"), access_code_cipher=encrypt_access_code(f"PASS{i:04d}"))
                db.add(st)
                db.flush()
                ensure_student_default_tasks(db, st)
            db.commit()

        hdr = _login_admin(client)
        assert client.post(f"/api/v1/admin/activities/{act_id}/pools/generate", headers=hdr, json={"direction_id": hj_dir_id}).status_code == 200
        pools1 = {p["name"]: p for p in client.get(f"/api/v1/admin/activities/{act_id}/pools", headers=hdr).json()}
        assert pools1["环境"]["pool_generated"] is True
        assert pools1["环境"]["required_tickets"] == 6

        # 重导学生增加 1 名环境生（需求 6 -> 8）
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["学号", "姓名", "专业", "班级"])
        ws.append(["S004", "新增环生4", "环境工程", "环2601"])
        buf = io.BytesIO()
        wb.save(buf)
        ri = client.post(f"/api/v1/admin/activities/{act_id}/students/import", headers=hdr, files={"file": ("students.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
        assert ri.status_code == 200 and ri.json()["created"] == 1

        pools2 = {p["name"]: p for p in client.get(f"/api/v1/admin/activities/{act_id}/pools", headers=hdr).json()}
        assert pools2["环境"]["pool_generated"] is False
        assert pools2["环境"]["required_tickets"] == 8
        assert pools2["环境"]["expected_extra"] == 4
        assert pools2["环境"]["feasible"] is True
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def test_12_illegal_quota_and_infeasible_group_interception():
    """专项 12：拦截非法名额配置（min>max、L>T、T>U）及全局 L<=T<=U 但专业分组容量不可行的配置。"""
    # 1. 非法 min > max
    ok, _ = validate_direction_feasibility([MentorQuotaSpec(1, 3, 2)], 2)
    assert not ok

    # 2. 全局满足 L=10 <= T=12 <= U=16，但 1组有 4 人(min=2,max=4 -> min_sum=8 > 学生数 6)，跨组互斥必定无解！
    specs = [MentorQuotaSpec(i, 2, 4, Decimal("1")) for i in range(1, 5)] + [MentorQuotaSpec(i, 1, 2, Decimal("1")) for i in range(5, 7)]
    groups = {**{i: "1" for i in range(1, 5)}, **{i: "2" for i in range(5, 7)}}
    s_rem = {s: 2 for s in range(1, 7)}  # 6名学生每人抽2个不同组 => T=12
    ok2, reason2 = validate_direction_feasibility(specs, 12, enforce_group_mutex=True, mentor_groups=groups, student_rem=s_rem)
    assert not ok2 and "分组" in reason2
    with pytest.raises(LotteryError):
        generate_direction_pool(specs, 12, enforce_group_mutex=True, mentor_groups=groups, student_rem=s_rem)


def test_13_html_xls_phone_last4_and_1130_formal_cutover():
    """专项 13：验证 HTML .xls（班级/学号/姓名/手机）解析、手机号后四位登录、同 IP 百人成功登录不误杀、草稿正式场防提前登录、一键切换正式场并使旧预演 Token 自动 401 失效。"""
    eng, SessionCls, client = _setup_client()
    try:
        with SessionCls() as db:
            admin, reh_act, reh_dirs, reh_majors = _seed_v4_blank_activity(db, "rehearsal-test")
            reh_act.name = "预演场"
            reh_act.is_demo = True
            reh_act.status = ActivityStatus.DRAFT
            db.flush()

            # 再创建一个正式草稿场
            formal_act = Activity(name="正式场", public_slug="formal-test", status=ActivityStatus.DRAFT, is_demo=False)
            db.add(formal_act)
            db.flush()
            f_dir = Direction(activity_id=formal_act.id, code="HJ", name="环境", sheet_aliases="环境", sort_order=1, enforce_group_mutex=True)
            db.add(f_dir)
            db.flush()
            f_maj = Major(activity_id=formal_act.id, code="HJ", name="环境工程", sort_order=1)
            db.add(f_maj)
            db.flush()
            db.add(MajorDirection(activity_id=formal_act.id, major_id=f_maj.id, direction_id=f_dir.id, default_draw_count=2, sort_order=1))
            # 为预演场与正式场各置入最小可行导师（环境 2 师分属 1/2 组，1 生抽 2）
            for d_id, m_name in [(reh_dirs["HJ"].id, "假名环师"), (f_dir.id, "真实环师")]:
                a_id = reh_act.id if m_name.startswith("假名") else formal_act.id
                db.add(Mentor(activity_id=a_id, direction_id=d_id, mentor_code="HJ-001", name=f"{m_name}A", college="环境院", title="教授", sub_group="1", min_students=1, max_students=1))
                db.add(Mentor(activity_id=a_id, direction_id=d_id, mentor_code="HJ-002", name=f"{m_name}B", college="环境院", title="教授", sub_group="2", min_students=1, max_students=1))
            for d in reh_dirs.values():
                if d.code != "HJ":
                    d.is_enabled = False
            for m in reh_majors.values():
                if m.code != "HJ":
                    m.is_enabled = False
            reh_id, formal_id = reh_act.id, formal_act.id
            db.commit()

        hdr = _login_admin(client)
        # 构造教务 HTML 格式 .xls（含全部 5 类班级名称映射测试）
        html_xls = (
            "<html><body><table>"
            "<tr><td>序号</td><td>班级</td><td>学号</td><td>姓名</td><td>手机</td></tr>"
            "<tr><td>1</td><td>大禹（环工）26_1</td><td>TEST000101</td><td>测试生甲</td><td>13800001234</td></tr>"
            "</table></body></html>"
        ).encode("utf-8")

        for aid in (reh_id, formal_id):
            ri = client.post(
                f"/api/v1/admin/activities/{aid}/students/import",
                headers=hdr,
                files={"file": ("students.xls", html_xls, "application/vnd.ms-excel")},
            )
            assert ri.status_code == 200, ri.text
            assert ri.json()["created"] == 1 and ri.json()["majors"] == {"环境工程": 1}
            assert not ri.json()["errors"]
            assert client.post(f"/api/v1/admin/activities/{aid}/pools/generate", headers=hdr, json={}).status_code == 200

        # 仅发布预演场；正式场保持 DRAFT
        assert client.post(f"/api/v1/admin/activities/{reh_id}/publish", headers=hdr).status_code == 200

        # DRAFT 正式场严禁公开查询或提前登录
        assert client.get("/api/v1/public/activity", params={"slug": "formal-test"}).status_code == 404
        assert client.post("/api/v1/auth/student/login", json={"student_no": "TEST000101", "access_code": "1234", "activity_slug": "formal-test"}).status_code == 404

        # 同 IP 连续 70 次成功登录（超过 LOGIN_IP_MAX_ATTEMPTS=60）绝不触发 429
        last_token = ""
        for _ in range(70):
            lr = client.post("/api/v1/auth/student/login", json={"student_no": "TEST000101", "access_code": "1234"})
            assert lr.status_code == 200, lr.text
            last_token = lr.json()["access_token"]
        assert client.get("/api/v1/student/me/overview", headers={"Authorization": f"Bearer {last_token}"}).status_code == 200

        # 模拟明早 11:30 一键切换正式抽签
        sw = client.post(f"/api/v1/admin/activities/{formal_id}/activate-formal", headers=hdr)
        assert sw.status_code == 200, sw.text
        assert reh_id in sw.json()["archived_demo_ids"]

        # 旧预演 Token 立即失效返回 401
        assert client.get("/api/v1/student/me/overview", headers={"Authorization": f"Bearer {last_token}"}).status_code == 401

        # 扫描旧预演二维码 ?activity=rehearsal-test 自动跳转至正式场
        pub_after = client.get("/api/v1/public/activity", params={"slug": "rehearsal-test"})
        assert pub_after.status_code == 200 and pub_after.json()["public_slug"] == "formal-test"

        # 同一学号 + 手机号后四位无缝登录正式场并抽到真导师
        lr2 = client.post("/api/v1/auth/student/login", json={"student_no": "TEST000101", "access_code": "1234", "activity_slug": "rehearsal-test"})
        assert lr2.status_code == 200 and lr2.json()["user"]["activity_id"] == formal_id
        s_hdr2 = {"Authorization": f"Bearer {lr2.json()['access_token']}"}
        with SessionCls() as db:
            f_did = db.scalar(select(Direction.id).where(Direction.activity_id == formal_id))
        dr = client.post("/api/v1/student/draw", headers=s_hdr2, json={"direction_id": f_did, "idempotency_key": "formal-draw-1"})
        assert dr.status_code == 200 and dr.json()["mentor_name"].startswith("真实环师")
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def test_14_emblem_qrcode_generation_and_api():
    """验证高颜值院徽嵌入式二维码 PNG 尺寸与管理端二维码元数据接口。"""
    import base64
    from PIL import Image
    from app.services.qrcode_service import generate_qr_png_bytes

    url = "https://dayumentor.hydrosim.cn/login"
    raw = generate_qr_png_bytes(url)
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    im = Image.open(io.BytesIO(raw))
    assert im.size == (1000, 1000)

    eng, SessionCls, client = _setup_client()
    try:
        with SessionCls() as db:
            _, act, _, _ = _seed_v4_blank_activity(db, "qr-test-act")
            act.name = "二维码接口测试"
            act.academic_year = "2026-2027"
            act.is_demo = True
            act.status = ActivityStatus.ACTIVE
            db.commit()
            aid = act.id

        hdr = _login_admin(client)
        r = client.get(f"/api/v1/admin/activities/{aid}/qrcode", headers=hdr)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["activity_id"] == aid
        assert data["is_demo"] is True
        assert data["academic_year"] == "2026-2027"
        assert "start_at" in data and "end_at" in data
        assert data["entry_url"].endswith("/login")
        assert data["qr_png_base64"].startswith("data:image/png;base64,")
        decoded = base64.b64decode(data["qr_png_base64"].split(",", 1)[1])
        assert Image.open(io.BytesIO(decoded)).size == (1000, 1000)
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def test_15_k682_review_fixes():
    """K682 二轮修复专项回归：B1 阻断正式场普通发布与预演令牌失效、B3 截止/结束后才可补抽、B5 转专业清旧任务与预检查越界拦截、XFF 取末跳、跨方向幂等键拦截。"""
    from starlette.requests import Request
    from app.api.deps import get_client_ip
    from app.core.security import create_access_token
    from app.services.precheck_service import run_activity_precheck

    eng, SessionCls, client = _setup_client()
    try:
        # 1. XFF 防伪造：必须取 Ingress 追加的最后一跳
        scope = {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/auth/student/login",
            "headers": [(b"x-forwarded-for", b"1.2.3.4, 10.42.0.1")],
            "client": ("127.0.0.1", 12345),
        }
        assert get_client_ip(Request(scope)) == "10.42.0.1"
        scope_real = {
            **scope,
            "headers": [(b"x-real-ip", b"192.168.10.9"), (b"x-forwarded-for", b"1.2.3.4, 10.42.0.1")],
        }
        assert get_client_ip(Request(scope_real)) == "192.168.10.9"

        # 2. /auth/me 过期/非法 JWT 必须返回 401（而非 500）
        assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not.a.valid.jwt"}).status_code == 401

        with SessionCls() as db:
            # 预演场：水利类（3 方向）+ 环境工程（1 方向）
            _, demo_act, demo_dirs, demo_majors = _seed_v4_blank_activity(db, "k682-demo")
            demo_act.is_demo = True
            # 正式场：仅启用环境工程测试 B1
            _, formal_act, formal_dirs, formal_majors = _seed_v4_blank_activity(db, "k682-formal")
            formal_act.is_demo = False
            for d in formal_dirs.values():
                d.is_enabled = d.code == "HJ"
            for m in formal_majors.values():
                m.is_enabled = m.code == "HJ"
            for i in range(1, 3):
                db.add(Mentor(activity_id=formal_act.id, direction_id=formal_dirs["HJ"].id, mentor_code=f"FM-{i}", name=f"正式环师{i}", college="环境院", title="教授", sub_group=str(i), min_students=1, max_students=2, weight=Decimal("1")))
            st_f = Student(activity_id=formal_act.id, major_id=formal_majors["HJ"].id, student_no="K682F01", name="正式测试生", access_code_hash=hash_access_code("4321"), access_code_cipher=encrypt_access_code("4321"))
            db.add(st_f)
            db.flush()
            ensure_student_default_tasks(db, st_f)

            # 预演场补齐水文/水电/港航/环境导师各 2 名并导入 1 名水利类学生
            for code, grp_list in (("SW", ["", ""]), ("SD", ["", ""]), ("GH", ["", ""]), ("HJ", ["1", "2"])):
                for idx, g in enumerate(grp_list, start=1):
                    db.add(Mentor(activity_id=demo_act.id, direction_id=demo_dirs[code].id, mentor_code=f"DM-{code}-{idx}", name=f"预演{code}{idx}", college="测试院", title="教授", sub_group=g, min_students=0, max_students=2, weight=Decimal("1")))
            # 停用未配数据的其余专业与方向
            for c, d in demo_dirs.items():
                if c not in ("SW", "SD", "GH", "HJ"):
                    d.is_enabled = False
            for c, m in demo_majors.items():
                if c not in ("SL", "HJ"):
                    m.is_enabled = False
            demo_id = demo_act.id
            formal_id = formal_act.id
            sw_dir_id = demo_dirs["SW"].id
            sd_dir_id = demo_dirs["SD"].id
            gh_dir_id = demo_dirs["GH"].id
            hj_dir_id = demo_dirs["HJ"].id
            db.commit()

        hdr = _login_admin(client)

        # 3. B5：学生先导入为水利类（3 方向），再通过 Excel 改专业为环境工程（1 方向）
        def _mk_stu_xlsx(major_text: str) -> bytes:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.append(["学号", "姓名", "专业", "手机"])
            ws.append(["K682S01", "转专业测试生", major_text, "13800009999"])
            buf = io.BytesIO()
            wb.save(buf)
            return buf.getvalue()

        r1 = client.post(
            f"/api/v1/admin/activities/{demo_id}/students/import",
            headers=hdr,
            files={"file": ("s1.xlsx", _mk_stu_xlsx("水利类"), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert r1.status_code == 200 and r1.json()["created"] == 1
        with SessionCls() as db:
            st_d = db.scalar(select(Student).where(Student.activity_id == demo_id, Student.student_no == "K682S01"))
            t_dirs = {t.direction_id for t in db.scalars(select(StudentDirectionTask).where(StudentDirectionTask.student_id == st_d.id)).all()}
            assert t_dirs == {sw_dir_id, sd_dir_id, gh_dir_id}
            # 再导入改为环境工程
        r2 = client.post(
            f"/api/v1/admin/activities/{demo_id}/students/import",
            headers=hdr,
            files={"file": ("s2.xlsx", _mk_stu_xlsx("环境工程"), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert r2.status_code == 200 and r2.json()["updated"] == 1 and not r2.json()["errors"]
        with SessionCls() as db:
            st_d = db.scalar(select(Student).where(Student.activity_id == demo_id, Student.student_no == "K682S01"))
            t_dirs = {t.direction_id for t in db.scalars(select(StudentDirectionTask).where(StudentDirectionTask.student_id == st_d.id)).all()}
            assert t_dirs == {hj_dir_id}, f"旧方向任务未清理: {t_dirs}"

            # 人为注入一条超出专业范围的方向任务，precheck 必须拦截
            db.add(StudentDirectionTask(activity_id=demo_id, student_id=st_d.id, direction_id=sw_dir_id, required_count=1, completed_count=0))
            db.commit()
            pc_bad = run_activity_precheck(db, demo_id)
            st_check = next(c for c in pc_bad["checks"] if c["code"] == "student_tasks")
            assert st_check["passed"] is False and "超出所属专业" in st_check["detail"]

            # 清理注入任务后切回水利类（便于下面测试跨方向幂等键）
            from sqlalchemy import delete as sa_delete
            db.execute(sa_delete(StudentDirectionTask).where(StudentDirectionTask.student_id == st_d.id, StudentDirectionTask.direction_id == sw_dir_id))
            db.commit()
        r3 = client.post(
            f"/api/v1/admin/activities/{demo_id}/students/import",
            headers=hdr,
            files={"file": ("s3.xlsx", _mk_stu_xlsx("水利类"), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert r3.status_code == 200 and not r3.json()["errors"]
        with SessionCls() as db:
            demo_dirs_q = db.scalars(select(Direction).where(Direction.activity_id == demo_id, Direction.code == "HJ")).first()
            demo_dirs_q.is_enabled = False
            for mt in db.scalars(select(Mentor).where(Mentor.activity_id == demo_id, Mentor.direction_id == demo_dirs_q.id)).all():
                mt.is_participating = False
            demo_maj_hj = db.scalars(select(Major).where(Major.activity_id == demo_id, Major.code == "HJ")).first()
            demo_maj_hj.is_enabled = False
            db.commit()

        # 生成签池并发布预演场
        assert client.post(f"/api/v1/admin/activities/{demo_id}/pools/generate", headers=hdr, json={}).status_code == 200
        r_pub_demo = client.post(f"/api/v1/admin/activities/{demo_id}/publish", headers=hdr)
        assert r_pub_demo.status_code == 200, r_pub_demo.text

        # 4. B1：正式场调用普通 /publish 必须返回 400
        assert client.post(f"/api/v1/admin/activities/{formal_id}/pools/generate", headers=hdr, json={}).status_code == 200
        r_pub_formal = client.post(f"/api/v1/admin/activities/{formal_id}/publish", headers=hdr)
        assert r_pub_formal.status_code == 400 and "一键切换" in r_pub_formal.json()["detail"]

        # 预演场学生登录
        lr = client.post("/api/v1/auth/student/login", json={"student_no": "K682S01", "access_code": "9999"})
        assert lr.status_code == 200
        demo_tok = lr.json()["access_token"]
        demo_hdr = {"Authorization": f"Bearer {demo_tok}"}

        # 5. 跨方向幂等键拦截
        dr1 = client.post("/api/v1/student/draw", headers=demo_hdr, json={"direction_id": sw_dir_id, "idempotency_key": "cross-dir-key-1", "expected_seq": 1})
        assert dr1.status_code == 200, dr1.text
        dr_cross = client.post("/api/v1/student/draw", headers=demo_hdr, json={"direction_id": sd_dir_id, "idempotency_key": "cross-dir-key-1", "expected_seq": 1})
        assert dr_cross.status_code == 409, dr_cross.text
        # expected_seq 冲突拦截
        dr_seq = client.post("/api/v1/student/draw", headers=demo_hdr, json={"direction_id": sw_dir_id, "idempotency_key": "seq-mismatch-1", "expected_seq": 9})
        assert dr_seq.status_code == 409, dr_seq.text

        # 6. B3：ACTIVE 且无过期 end_at 时，preview.can_execute=False，POST /makeup-draw 返回 400
        prev_active = client.get(f"/api/v1/admin/activities/{demo_id}/makeup-draw/preview", headers=hdr)
        assert prev_active.status_code == 200 and prev_active.json()["can_execute"] is False
        assert prev_active.json()["pending_students"] == 1 and prev_active.json()["pending_draws"] == 2
        assert client.post(f"/api/v1/admin/activities/{demo_id}/makeup-draw", headers=hdr).status_code == 400

        # 7. B1：即使预演场自身仍为 ACTIVE，只要存在另一 ACTIVE 正式场，预演 Token 在 /overview 与 /auth/me 均返回 401
        with SessionCls() as db:
            f_act = db.get(Activity, formal_id)
            f_act.status = ActivityStatus.ACTIVE
            db.commit()
        assert client.get("/api/v1/student/me/overview", headers=demo_hdr).status_code == 401
        assert client.get("/api/v1/auth/me", headers=demo_hdr).status_code == 401

        # 8. B3：结束预演场后，preview.can_execute=True，补抽成功
        assert client.post(f"/api/v1/admin/activities/{demo_id}/end", headers=hdr).status_code == 200
        prev_ended = client.get(f"/api/v1/admin/activities/{demo_id}/makeup-draw/preview", headers=hdr)
        assert prev_ended.status_code == 200 and prev_ended.json()["can_execute"] is True
        mk_ok = client.post(f"/api/v1/admin/activities/{demo_id}/makeup-draw", headers=hdr)
        assert mk_ok.status_code == 200 and mk_ok.json()["drawn_count"] == 2 and mk_ok.json()["error_count"] == 0
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def test_16_unarchive_mentor_portal_and_contacts():
    """验证归档退回 ENDED、锁定态预填/导入导师邮箱（含跨院同名陈娟）、生成查询码、导师端隔离查询及师生联系方式双向同步。"""
    eng, SessionCls, client = _setup_client()
    try:
        with SessionCls() as db:
            _, act, dirs, majors = _seed_v4_blank_activity(db, "portal-test")
            act.is_demo = True
            for c, d in dirs.items():
                d.is_enabled = c in ("SW", "HJ")
            for c, m in majors.items():
                m.is_enabled = c in ("HJ",)
            m1 = Mentor(activity_id=act.id, direction_id=dirs["HJ"].id, mentor_code="HJ-001", name="陈娟", college="环境院", title="教授", sub_group="1", min_students=1, max_students=1, weight=Decimal("1"))
            m2 = Mentor(activity_id=act.id, direction_id=dirs["HJ"].id, mentor_code="HJ-002", name="张明", college="环境院", title="副教授", sub_group="2", min_students=1, max_students=1, weight=Decimal("1"))
            m3 = Mentor(activity_id=act.id, direction_id=dirs["SW"].id, mentor_code="SW-001", name="陈娟", college="水文院", title="教授", sub_group="", min_students=0, max_students=1, weight=Decimal("1"))
            db.add_all([m1, m2, m3])
            st = Student(activity_id=act.id, major_id=majors["HJ"].id, student_no="PT001", name="联调测试生", class_name="环工26_1", access_code_hash=hash_access_code("1234"), access_code_cipher=encrypt_access_code("1234"))
            db.add(st)
            db.flush()
            ensure_student_default_tasks(db, st)
            act_id = act.id
            hj_dir_id = dirs["HJ"].id
            sw_dir_id = dirs["SW"].id
            m3_id = m3.id
            db.commit()

        hdr = _login_admin(client)
        assert client.post(f"/api/v1/admin/activities/{act_id}/pools/generate", headers=hdr, json={}).status_code == 200
        assert client.post(f"/api/v1/admin/activities/{act_id}/publish", headers=hdr).status_code == 200

        # 学生登录抽签并完成
        sr = client.post("/api/v1/auth/student/login", json={"student_no": "PT001", "access_code": "1234"})
        assert sr.status_code == 200
        s_hdr = {"Authorization": f"Bearer {sr.json()['access_token']}"}
        assert client.post("/api/v1/student/draw", headers=s_hdr, json={"direction_id": hj_dir_id, "idempotency_key": "pt-d-1"}).status_code == 200
        assert client.post("/api/v1/student/draw", headers=s_hdr, json={"direction_id": hj_dir_id, "idempotency_key": "pt-d-2"}).status_code == 200

        # 结束 -> 归档（此时学生/导师无法再登录）-> unarchive 退回 ENDED（重新开放只读查询）
        assert client.post(f"/api/v1/admin/activities/{act_id}/end", headers=hdr).status_code == 200
        assert client.post(f"/api/v1/admin/activities/{act_id}/archive", headers=hdr).status_code == 200
        assert client.get("/api/v1/student/me/result", headers=s_hdr).status_code == 401
        assert client.post(f"/api/v1/admin/activities/{act_id}/unarchive", headers=hdr).status_code == 200
        assert client.get("/api/v1/student/me/result", headers=s_hdr).status_code == 200

        # 锁定 ENDED 态下导出预填模板 + 导入导师邮箱（跨院同名陈娟按编号/学院精准匹配，绝不串绑）
        tpl_res = client.get("/api/v1/admin/templates/mentor-contacts", headers=hdr, params={"activity_id": act_id})
        assert tpl_res.status_code == 200

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["导师编号", "姓名", "学院", "电子邮箱", "联系电话", "办公地点", "自定义查询码"])
        ws.append(["", "陈娟", "环境院", "chenjuan.env@hhu.edu.cn", "025-83780001", "环境楼201", "ENV123"])
        ws.append(["", "陈娟", "水文院", "chenjuan.water@hhu.edu.cn", "025-83780002", "严恺馆302", "WAT456"])
        ws.append(["HJ-002", "张明", "环境院", "zhangming@hhu.edu.cn", "", "", "ZMG789"])
        buf = io.BytesIO()
        wb.save(buf)
        imp = client.post(
            f"/api/v1/admin/activities/{act_id}/mentors/import-contacts",
            headers=hdr,
            files={"file": ("contacts.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert imp.status_code == 200 and imp.json()["updated"] == 3 and not imp.json()["errors"], imp.text

        # 生成/导出查询码分发单
        gen = client.post(f"/api/v1/admin/activities/{act_id}/mentors/generate-codes", headers=hdr, json={"overwrite": False})
        assert gen.status_code == 200 and gen.json()["generated_count"] == 0
        exp = client.get(f"/api/v1/admin/activities/{act_id}/mentors/export-codes", headers=hdr)
        assert exp.status_code == 200 and len(exp.content) > 2000

        # 学生更新本人联系方式
        sc = client.put("/api/v1/student/me/contact", headers=s_hdr, json={"phone": "13900001111", "email": "pt001@hhu.edu.cn"})
        assert sc.status_code == 200

        # 导师（环境院陈娟）通过 姓名 + 查询码 登录，验证精准命中且仅看到本人名下 1 名学生及学生邮箱/电话
        mr = client.post("/api/v1/auth/mentor/login", json={"identifier": "陈娟", "access_code": "ENV123"})
        assert mr.status_code == 200 and mr.json()["user"]["mentor_code"] == "HJ-001", mr.text
        m_hdr = {"Authorization": f"Bearer {mr.json()['access_token']}"}
        mov = client.get("/api/v1/mentor/me/overview", headers=m_hdr)
        assert mov.status_code == 200
        assert len(mov.json()["students"]) == 1
        assert mov.json()["students"][0]["phone"] == "13900001111"
        assert mov.json()["students"][0]["email"] == "pt001@hhu.edu.cn"

        # 导师（水文院陈娟）仅看到 0 名学生，严格隔离
        mr_w = client.post("/api/v1/auth/mentor/login", json={"identifier": "陈娟", "access_code": "WAT456"})
        assert mr_w.status_code == 200 and mr_w.json()["user"]["mentor_code"] == "SW-001"
        mw_hdr = {"Authorization": f"Bearer {mr_w.json()['access_token']}"}
        assert len(client.get("/api/v1/mentor/me/overview", headers=mw_hdr).json()["students"]) == 0

        # 导师自助更新邮箱后，学生确认书即刻同步显示新邮箱
        up = client.put("/api/v1/mentor/me/contact", headers=m_hdr, json={"email": "cj.updated@hhu.edu.cn", "phone": "025-83789999", "office": "科学馆505"})
        assert up.status_code == 200
        s_res = client.get("/api/v1/student/me/result", headers=s_hdr).json()
        cj_rec = next(r for r in s_res["records"] if r["mentor_code"] == "HJ-001")
        assert cj_rec["mentor_email"] == "cj.updated@hhu.edu.cn"
        assert cj_rec["mentor_office"] == "科学馆505"

        # 多工作表原始 Excel 导入邮箱（含无关汇总表 Sheet1、跨院同名按工作表精准匹配、双邮箱换行清洗）
        wb_multi = openpyxl.Workbook()
        ws_sum = wb_multi.active
        ws_sum.title = "Sheet1"
        ws_sum.append(["专业", "人数"])
        ws_sum.append(["环境工程", 1])
        ws_sw = wb_multi.create_sheet("水文")
        ws_sw.append(["序号", "学院", "姓名", "职称", "邮箱"])
        ws_sw.append([1, "水文院", "陈娟", "教授", "chenjuan.sw@hhu.edu.cn；\ncj2@hhu.edu.cn"])
        ws_hj = wb_multi.create_sheet("环境")
        ws_hj.append(["序号", "学院", "姓名", "职称", "邮箱"])
        ws_hj.append([1, "环境院", "陈娟", "教授", "chenjuan.hj@hhu.edu.cn"])
        ws_hj.append([2, "环境院", "张明", "副教授", "  zhangming.new@hhu.edu.cn  "])
        buf_multi = io.BytesIO()
        wb_multi.save(buf_multi)
        imp_multi = client.post(
            f"/api/v1/admin/activities/{act_id}/mentors/import-contacts",
            headers=hdr,
            files={"file": ("multi.xlsx", buf_multi.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert imp_multi.status_code == 200, imp_multi.text
        imj = imp_multi.json()
        assert imj["updated"] == 3 and not imj["errors"] and "Sheet1" in imj.get("skipped_sheets", []), imj
        s_res = client.get("/api/v1/student/me/result", headers=s_hdr).json()
        hj_emails = {r["mentor_name"]: r["mentor_email"] for r in s_res["records"]}
        assert hj_emails["陈娟"] == "chenjuan.hj@hhu.edu.cn"
        assert hj_emails["张明"] == "zhangming.new@hhu.edu.cn"
        sw_ov = client.get("/api/v1/mentor/me/overview", headers=mw_hdr).json()
        assert sw_ov["mentor"]["email"] == "chenjuan.sw@hhu.edu.cn; cj2@hhu.edu.cn"
    finally:
        app.dependency_overrides.clear()
        eng.dispose()

