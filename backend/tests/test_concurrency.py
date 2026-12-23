"""高并发与可靠性集成测试（覆盖任务书 8.2 全部 7 大场景）。

说明：使用独立临时数据库（不污染正式/演示数据），启动真实 FastAPI ASGI 服务，
模拟 >= 240 个并发客户端协程争抢真实 407 张签池。
"""
import asyncio
from pathlib import Path
import tempfile
import uuid

import httpx
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.core.security import decrypt_access_code
from app.main import app
from app.models.entities import (
    Direction,
    DrawRecord,
    Mentor,
    PoolTicket,
    Student,
    StudentDirectionTask,
    TicketStatus,
)
from scripts.seed_demo import ensure_admin, seed_demo_activity


def _setup_isolated_app(tmp_dir: Path):
    db_file = tmp_dir / "concurrency_test.db"
    url = f"sqlite:///{db_file.as_posix()}"
    from sqlalchemy.pool import NullPool
    eng = create_engine(url, connect_args={"check_same_thread": False, "timeout": 60}, poolclass=NullPool)

    from sqlalchemy import event

    @event.listens_for(eng, "connect")
    def _pragma(dbapi_conn, _rec):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA busy_timeout=60000")
        cur.close()

    TestingSession = sessionmaker(bind=eng, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=eng)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return eng, TestingSession


@pytest.mark.asyncio
async def test_240_concurrent_clients_all_scenarios():
    with tempfile.TemporaryDirectory() as td:
        eng, TestingSession = _setup_isolated_app(Path(td))
        try:
            with TestingSession() as db:
                admin = ensure_admin(db)
                act = seed_demo_activity(
                    db,
                    admin,
                    slug="conc-test",
                    publish=True,
                    add_civil_pre_assign=False,
                    print_test_accounts=False,
                )
                act_id = act.id
                admin_user = admin.username
                students = db.scalars(select(Student).where(Student.activity_id == act_id)).all()
                student_creds = [
                    (s.id, s.student_no, decrypt_access_code(s.access_code_cipher))
                    for s in students
                ]
                student_tasks: dict[int, list[tuple[int, int]]] = {}
                for s in students:
                    ts = db.scalars(
                        select(StudentDirectionTask).where(StudentDirectionTask.student_id == s.id)
                    ).all()
                    student_tasks[s.id] = [(t.direction_id, t.required_count) for t in ts]

            from app.core.config import settings

            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver", timeout=30.0) as client:
                # 管理员登录
                r = await client.post("/api/v1/auth/admin/login", json={"username": admin_user, "password": settings.INITIAL_ADMIN_PASSWORD})
                assert r.status_code == 200
                admin_token = r.json()["access_token"]
                admin_headers = {"Authorization": f"Bearer {admin_token}"}

                # 为前 153 名学生全部获取真实 JWT（跳过 IP 登录限流直接签发测试 token，模拟 153 台手机已扫码登录）
                from app.core.security import create_access_token
                tokens = {
                    sid: create_access_token(str(sid), "student", {"activity_id": act_id, "student_no": sno})
                    for sid, sno, _ in student_creds
                }

                # 场景 1 & 4：同一学生（水利第1名）同时连点 10 次，使用相同 idempotency_key -> 仅产生 1 条结果且全部返回相同导师
                s0_id = student_creds[0][0]
                s0_dir = student_tasks[s0_id][0][0]
                same_key = f"idem-repeat-{uuid.uuid4().hex}"
                res_same = await asyncio.gather(*[
                    client.post(
                        "/api/v1/student/draw",
                        headers={"Authorization": f"Bearer {tokens[s0_id]}"},
                        json={"direction_id": s0_dir, "idempotency_key": same_key},
                    )
                    for _ in range(10)
                ])
                ok_same = [x.json() for x in res_same if x.status_code == 200]
                assert len(ok_same) >= 1
                first_mentor = ok_same[0]["mentor_code"]
                assert all(x["mentor_code"] == first_mentor for x in ok_same)

                # 场景 2：同一账号（水利第2名）多设备同时抢同一方向（不同 idempotency_key） -> 仅成功 1 次
                s1_id = student_creds[1][0]
                s1_dir = student_tasks[s1_id][0][0]
                res_multi_dev = await asyncio.gather(*[
                    client.post(
                        "/api/v1/student/draw",
                        headers={"Authorization": f"Bearer {tokens[s1_id]}"},
                        json={"direction_id": s1_dir, "idempotency_key": f"dev-{i}-{uuid.uuid4().hex[:8]}"},
                    )
                    for i in range(6)
                ])
                assert sum(1 for x in res_multi_dev if x.status_code == 200) == 1

                # 场景 5：验证抽签成功未收响应后通过 overview 恢复
                ov = await client.get("/api/v1/student/me/overview", headers={"Authorization": f"Bearer {tokens[s0_id]}"})
                assert ov.status_code == 200
                assert ov.json()["summary"]["total_completed"] == 1

                # 场景 6：暂停活动 -> 学生抽签被拦截 -> 恢复活动
                pr = await client.post(f"/api/v1/admin/activities/{act_id}/pause", headers=admin_headers)
                assert pr.status_code == 200
                blocked = await client.post(
                    "/api/v1/student/draw",
                    headers={"Authorization": f"Bearer {tokens[s1_id]}"},
                    json={"direction_id": student_tasks[s1_id][1][0], "idempotency_key": f"paused-{uuid.uuid4().hex[:8]}"},
                )
                assert blocked.status_code == 403
                rr = await client.post(f"/api/v1/admin/activities/{act_id}/resume", headers=admin_headers)
                assert rr.status_code == 200

                # 场景 3：发起 240+ 并发请求集中抢签（覆盖除最后 3 名学生外的所有任务，留给管理员补抽测试）
                leave_for_makeup = {student_creds[-1][0], student_creds[-2][0], student_creds[-3][0]}
                draw_jobs = []
                for sid, _, _ in student_creds:
                    if sid in leave_for_makeup:
                        continue
                    for did, req_cnt in student_tasks[sid]:
                        for seq in range(req_cnt):
                            # 已抽完的那 2 个跳过
                            if sid == s0_id and did == s0_dir and seq == 0:
                                continue
                            if sid == s1_id and did == s1_dir and seq == 0:
                                continue
                            draw_jobs.append((sid, did, f"bulk-{sid}-{did}-{seq}"))

                # 按多批并发冲击（每批超过 200 并发请求），确保土木同学生连续多抽也最终完成
                for _wave in range(3):
                    pending_jobs = []
                    for sid, did, key in draw_jobs:
                        pending_jobs.append(
                            client.post(
                                "/api/v1/student/draw",
                                headers={"Authorization": f"Bearer {tokens[sid]}"},
                                json={"direction_id": did, "idempotency_key": key},
                            )
                        )
                    wave_res = await asyncio.gather(*pending_jobs)
                    # 所有成功或幂等回放均应为 200
                    bad = [x for x in wave_res if x.status_code not in (200, 409)]
                    assert not bad, f"存在意外错误响应: {[(b.status_code, b.text) for b in bad[:5]]}"

                # 场景 7：活动结束后剩余 3 名学生由管理员执行截止后统一随机补抽（B3）
                er = await client.post(f"/api/v1/admin/activities/{act_id}/end", headers=admin_headers)
                assert er.status_code == 200
                mk = await client.post(f"/api/v1/admin/activities/{act_id}/makeup-draw", headers=admin_headers)
                assert mk.status_code == 200
                assert mk.json()["error_count"] == 0
                assert mk.json()["drawn_count"] > 0

            # 最终全局一致性断言（V4：5 专业 / 8 方向 / 192 生 / 288 师 / 484 席位 + 跨组互斥）
            with TestingSession() as db:
                recs = db.scalars(select(DrawRecord).where(DrawRecord.activity_id == act_id)).all()
                assert len(recs) == 484, f"总记录数应为 484，实际 {len(recs)}"
                assert len({r.ticket_id for r in recs}) == 484
                assert len({(r.student_id, r.mentor_id) for r in recs}) == 484

                dirs = db.scalars(select(Direction).where(Direction.activity_id == act_id)).all()
                dir_map = {d.id: d for d in dirs}
                for d in dirs:
                    assert d.remaining_tickets_count == 0, f"方向 {d.name} 剩余签不为 0: {d.remaining_tickets_count}"
                    assert d.drawn_tickets_count == d.total_required_tickets

                rem_available = db.scalars(
                    select(PoolTicket).where(PoolTicket.activity_id == act_id, PoolTicket.status == TicketStatus.AVAILABLE)
                ).all()
                assert len(rem_available) == 0

                mentors = db.scalars(select(Mentor).where(Mentor.activity_id == act_id)).all()
                mentor_map = {m.id: m for m in mentors}
                from collections import Counter
                m_cnt = Counter(r.mentor_id for r in recs)
                for m in mentors:
                    assert m.min_students <= m_cnt[m.id] <= m.max_students
                    assert m.drawn_count == m_cnt[m.id]

                # 校验土木、力学与环境等开启 enforce_group_mutex 的方向 0 同组冲突
                stu_dir_groups: dict[tuple[int, int], set[str]] = {}
                for r in recs:
                    d = dir_map[r.direction_id]
                    if d.enforce_group_mutex:
                        g = (mentor_map[r.mentor_id].sub_group or "").strip()
                        if g:
                            key = (r.student_id, r.direction_id)
                            used = stu_dir_groups.setdefault(key, set())
                            assert g not in used, f"方向 {d.name} 学生ID={r.student_id} 出现同组({g}组)重复!"
                            used.add(g)

                dist = Counter(m_cnt[m.id] for m in mentors)
                assert dict(sorted(dist.items())) == {1: 137, 2: 107, 3: 43, 4: 1}, f"分布异常: {dist}"

            print("\n[240+并发测试通过] 484 组师生关系零超发、零重复、零同组冲突、零丢失，最终分布精确为 {1: 137, 2: 107, 3: 43, 4: 1}")
        finally:
            app.dependency_overrides.pop(get_db, None)
            eng.dispose()
