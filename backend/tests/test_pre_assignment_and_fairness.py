"""先行定向备案、签池 SHA-256 封存指纹、阳光公示接口与 Excel 导入姓名脱敏专项测试。"""
import io
from decimal import Decimal

import openpyxl
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import encrypt_access_code, hash_access_code, hash_password
from app.main import app
from app.models.entities import (
    Activity,
    ActivityStatus,
    Admin,
    Direction,
    DrawRecord,
    DrawSource,
    Major,
    MajorDirection,
    Mentor,
    PoolTicket,
    Student,
    TicketStatus,
    TicketType,
)
from app.services.draw_service import (
    assign_major_extra_quota,
    ensure_student_default_tasks,
    generate_pools_for_activity,
)
from app.services.excel_service import (
    generate_anonymized_mentor_name,
    import_raw_mentors_excel,
    import_template_mentors_excel,
)


def _setup_test_app():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestingSession, TestClient(app)


def test_pre_assignment_civil_flow_and_fairness_public():
    TestingSession, client = _setup_test_app()
    try:
        db = TestingSession()
        admin = Admin(
            username="tester",
            password_hash=hash_password("Test@12345"),
            display_name="测试管理员",
            role="superadmin",
        )
        db.add(admin)
        act = Activity(
            name="土木定向备案测试",
            public_slug="civil-pre-test",
            status=ActivityStatus.DRAFT,
            is_demo=True,
        )
        db.add(act)
        db.flush()

        d_tm = Direction(activity_id=act.id, code="TM", name="土木", sort_order=1, is_enabled=True)
        db.add(d_tm)
        db.flush()

        maj = Major(activity_id=act.id, code="TM", name="土木工程", sort_order=1, is_enabled=True)
        db.add(maj)
        db.flush()
        db.add(MajorDirection(activity_id=act.id, major_id=maj.id, direction_id=d_tm.id, default_draw_count=2, sort_order=1))

        # 32 位土木导师 (min=1, max=1)
        mentors = []
        for i in range(1, 33):
            mt = Mentor(
                activity_id=act.id,
                direction_id=d_tm.id,
                mentor_code=f"SIM-TM-{i:03d}",
                name=generate_anonymized_mentor_name("TM", i),
                college="土木测试院",
                title="教授",
                min_students=1,
                max_students=1,
                weight=Decimal("1.0000"),
                is_participating=True,
                is_simulated=True,
            )
            db.add(mt)
            mentors.append(mt)

        # 15 名土木学生
        students = []
        for i in range(1, 16):
            code = f"TM{i:06d}"
            st = Student(
                activity_id=act.id,
                major_id=maj.id,
                student_no=f"202603{i:03d}",
                name=f"[模拟]土木学生{i:02d}",
                class_name="土木2601",
                access_code_hash=hash_access_code(code),
                access_code_cipher=encrypt_access_code(code),
                is_simulated=True,
            )
            db.add(st)
            db.flush()
            ensure_student_default_tasks(db, st)
            students.append(st)

        assign_major_extra_quota(
            db,
            major_id=maj.id,
            direction_id=d_tm.id,
            extra_count=2,
            mode="RANDOM",
            manual_student_ids=None,
            actor_id=admin.id,
            actor_name=admin.username,
        )
        maj.extra_quota_locked = True
        generate_pools_for_activity(db, activity_id=act.id, actor_id=admin.id, actor_name=admin.username)
        db.commit()

        # 登录管理员
        r = client.post("/api/v1/auth/admin/login", json={"username": "tester", "password": "Test@12345"})
        assert r.status_code == 200
        a_hdr = {"Authorization": f"Bearer {r.json()['access_token']}"}

        # 依据 V4 最终确认规则：严禁指定具体指导教师（返回 403）
        target_s = students[1]
        target_m = mentors[0]
        r_pre_block = client.post(
            f"/api/v1/admin/activities/{act.id}/pre-assignments",
            headers=a_hdr,
            json={
                "student_id": target_s.id,
                "mentor_id": target_m.id,
                "remark": "尝试指定导师",
            },
        )
        assert r_pre_block.status_code == 403, r_pre_block.text

        # 核验签池：0 张定向备案签，32 张随机签 (AVAILABLE)
        db.expire_all()
        pre_tks = db.scalars(select(PoolTicket).where(PoolTicket.activity_id == act.id, PoolTicket.ticket_type == TicketType.PRE_ASSIGNED)).all()
        avail_tks = db.scalars(select(PoolTicket).where(PoolTicket.activity_id == act.id, PoolTicket.status == TicketStatus.AVAILABLE)).all()
        assert len(pre_tks) == 0
        assert len(avail_tks) == 32

        # 预检查通过并发布锁定
        r_pc = client.post(f"/api/v1/admin/activities/{act.id}/precheck", headers=a_hdr)
        assert r_pc.status_code == 200
        assert r_pc.json()["can_publish"] is True

        r_pub = client.post(f"/api/v1/admin/activities/{act.id}/publish", headers=a_hdr)
        assert r_pub.status_code == 200
        assert len(r_pub.json()["pool_commitment_hash"]) == 64

        # 发布锁定后同样禁止新增定向备案
        r_block_add = client.post(
            f"/api/v1/admin/activities/{act.id}/pre-assignments",
            headers=a_hdr,
            json={"student_id": students[2].id, "mentor_id": mentors[1].id, "remark": "非法中途添加"},
        )
        assert r_block_add.status_code == 403

        # 公开阳光公示接口核验（有 64 位 SHA-256 指纹，不泄露未抽导师列表）
        r_fair = client.get("/api/v1/public/fairness", params={"slug": "civil-pre-test"})
        assert r_fair.status_code == 200
        fair = r_fair.json()
        assert len(fair["pool_commitment_hash"]) == 64
        assert fair["totals"]["total_pre_assigned"] == 0
        assert fair["totals"]["total_random_pool"] == 32
        assert "mentors" not in fair["directions"][0]

        # 全部学生完成全部随机抽签
        for idx, st in enumerate(students):
            code = f"TM{idx + 1:06d}"
            lr = client.post("/api/v1/auth/student/login", json={"student_no": st.student_no, "access_code": code, "activity_slug": "civil-pre-test"})
            assert lr.status_code == 200
            s_hdr = {"Authorization": f"Bearer {lr.json()['access_token']}"}
            ov = client.get("/api/v1/student/me/overview", headers=s_hdr).json()
            rem = ov["directions"][0]["remaining_count"]
            for seq_i in range(rem):
                dr = client.post(
                    "/api/v1/student/draw",
                    headers=s_hdr,
                    json={"direction_id": d_tm.id, "idempotency_key": f"test-idem-{st.id}-{seq_i}"},
                )
                assert dr.status_code == 200, dr.text

        # 核验最终全局 32 组关系、每位导师恰好 1 人、全部来自学生在线随机抽签
        db.expire_all()
        recs = db.scalars(select(DrawRecord).where(DrawRecord.activity_id == act.id)).all()
        assert len(recs) == 32
        assert len({r.mentor_id for r in recs}) == 32
        assert len({(r.student_id, r.mentor_id) for r in recs}) == 32
        assert sum(1 for r in recs if r.source == DrawSource.PRE_ASSIGNED) == 0
        assert sum(1 for r in recs if r.source == DrawSource.STUDENT_ONLINE) == 32
        db.close()
    finally:
        app.dependency_overrides.clear()


def test_excel_import_anonymize_names():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine)
    db = TestingSession()
    try:
        act = Activity(name="脱敏导入测试", public_slug="anon-test", status=ActivityStatus.DRAFT, is_demo=True)
        db.add(act)
        db.flush()
        d_sw = Direction(activity_id=act.id, code="SW", name="水文", sheet_aliases="水文", sort_order=1)
        db.add(d_sw)
        db.flush()

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "水文"
        ws.append(["序号", "学院", "姓名", "职称", "最少分配数量", "最多分配数量"])
        ws.append([1, "真实学院A", "真实导师张三丰", "教授", 2, 3])
        ws.append([2, "真实学院B", "真实导师李四光", "副教授", 1, 2])
        buf = io.BytesIO()
        wb.save(buf)

        res = import_raw_mentors_excel(db, activity_id=act.id, file_bytes=buf.getvalue(), anonymize_names=True)
        assert res["created"] == 2
        mentors = db.scalars(select(Mentor).where(Mentor.activity_id == act.id)).all()
        for m in mentors:
            assert "张三丰" not in m.name
            assert "李四光" not in m.name
            assert "真实学院" not in m.college
            assert m.is_simulated is True

        # 标准模板导入脱敏
        wb2 = openpyxl.Workbook()
        ws2 = wb2.active
        ws2.append(["导师编号", "导师方向", "姓名", "所属学院", "职称", "最少分配数量", "最多分配数量", "抽签权重", "是否参与"])
        ws2.append(["SW-099", "水文", "真实导师王五", "真实学院C", "教授", 1, 2, 1, "是"])
        buf2 = io.BytesIO()
        wb2.save(buf2)
        res2 = import_template_mentors_excel(db, activity_id=act.id, file_bytes=buf2.getvalue(), anonymize_names=True)
        assert res2["created"] == 1
        m3 = db.scalar(select(Mentor).where(Mentor.mentor_code == "SW-099"))
        assert m3 and "王五" not in m3.name and m3.is_simulated is True
    finally:
        db.close()


def test_group_mutex_civil_and_mechanics_500_rounds():
    """验证土木(32师14/12/6, 15生32席)与力学(15师5/5/5, 23生46席)跨专业分组互斥 500 轮零死锁、零同组冲突。"""
    import secrets
    from collections import Counter
    from app.services.lottery_engine import (
        MentorQuotaSpec,
        generate_direction_pool,
        pick_ticket_for_student,
        select_extra_draw_students,
        summarize_distribution,
    )

    # 1. 力学: 15师(各组5人, min=3, max=4), 23生每人抽2次 => L=45, R=1, T=46, 分布 {3: 14, 4: 1}
    lx_specs = [MentorQuotaSpec(i, 3, 4, Decimal("1")) for i in range(1, 16)]
    lx_groups = {i: str(((i - 1) // 5) + 1) for i in range(1, 16)}
    lx_students = list(range(101, 124))

    for _ in range(500):
        pool = generate_direction_pool(lx_specs, 46)
        assert (pool.base_count, pool.extra_count, pool.total_required) == (45, 1, 46)
        tickets = [(k + 1, tk.mentor_id) for k, tk in enumerate(pool.tickets)]
        s_rem = {s: 2 for s in lx_students}
        m_rem = dict(pool.mentor_allocations)
        drawn: set[tuple[int, int]] = set()
        order = [s for s in lx_students for _ in range(2)]
        for i in range(len(order) - 1, 0, -1):
            j = secrets.randbelow(i + 1)
            order[i], order[j] = order[j], order[i]
        m_cnt: Counter[int] = Counter()
        s_grps: dict[int, set[str]] = {s: set() for s in lx_students}
        for s in order:
            tid, mid = pick_ticket_for_student(
                s, tickets, s_rem, m_rem, drawn,
                enforce_group_mutex=True, mentor_groups=lx_groups,
            )
            idx = next(k for k, it in enumerate(tickets) if it[0] == tid)
            tickets[idx] = tickets[-1]
            tickets.pop()
            s_rem[s] -= 1
            m_rem[mid] -= 1
            drawn.add((s, mid))
            m_cnt[mid] += 1
            g = lx_groups[mid]
            assert g not in s_grps[s], "力学出现同专业分组重复！"
            s_grps[s].add(g)
        assert not tickets
        assert summarize_distribution(m_cnt[i] for i in range(1, 16)) == {3: 14, 4: 1}

    # 2. 土木: 32师(1组14人, 2组12人, 3组6人, min=1, max=1), 15生(13×2+2×3=32) + 1组先行备案
    tm_specs = [MentorQuotaSpec(i, 1, 1, Decimal("1")) for i in range(1, 33)]
    tm_groups = {
        **{i: "1" for i in range(1, 15)},
        **{i: "2" for i in range(15, 27)},
        **{i: "3" for i in range(27, 33)},
    }
    tm_students = list(range(201, 216))

    for _ in range(500):
        extra_2 = set(select_extra_draw_students(tm_students, 2))
        s_rem = {s: (3 if s in extra_2 else 2) for s in tm_students}
        # 模拟 1 组先行备案：学生 202 <-> 导师 26 (2组)
        drawn = {(202, 26)}
        s_rem[202] -= 1
        eff_specs = [sp for sp in tm_specs if sp.mentor_id != 26]
        pool = generate_direction_pool(eff_specs, 31)
        tickets = [(k + 1, tk.mentor_id) for k, tk in enumerate(pool.tickets)]
        m_rem = dict(pool.mentor_allocations)
        order = [s for s, rem in s_rem.items() for _ in range(rem)]
        for i in range(len(order) - 1, 0, -1):
            j = secrets.randbelow(i + 1)
            order[i], order[j] = order[j], order[i]
        s_grps = {s: set() for s in tm_students}
        s_grps[202].add(tm_groups[26])
        for s in order:
            tid, mid = pick_ticket_for_student(
                s, tickets, s_rem, m_rem, drawn,
                enforce_group_mutex=True, mentor_groups=tm_groups,
            )
            idx = next(k for k, it in enumerate(tickets) if it[0] == tid)
            tickets[idx] = tickets[-1]
            tickets.pop()
            s_rem[s] -= 1
            m_rem[mid] -= 1
            drawn.add((s, mid))
            g = tm_groups[mid]
            assert g not in s_grps[s], "土木出现同专业分组重复！"
            s_grps[s].add(g)
        assert not tickets
        assert len(drawn) == 32

