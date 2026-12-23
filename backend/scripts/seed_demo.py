"""初始化演示与验收数据脚本（V4 最终业务规则全假名脱敏版：5 专业 / 8 方向 / 192 学生 / 288 导师 / 484 席位）。

说明：
1. 严格保留与三份最终业务 Excel 100% 一致的规模、职称、专业分组与上下限结构：
   - 水利类（98人）：水文 46师 (L=86, R=12, T=98) / 水电 93师 (L=93, R=5, T=98) / 港航 41师 (L=81, R=17, T=98)
   - 电子信息类（39人）：人工智能 21师 (L=21, R=18, T=39) / 通信 22师 (L=23, R=16, T=39)
   - 土木工程（15人，跨组互斥）：土木 32师 (1组14人/2组12人/3组6人，全部 1~1，L=32, R=0, T=32；13人抽2+2人抽3，禁止指定导师)
   - 工程力学（23人，跨组互斥）：力学 15师 (1组5人/2组5人/3组5人，全部 3~4，L=45, R=1, T=46；每人抽2)
   - 环境工程（17人，跨组互斥）：环境 18师 (1组9人/2组9人，全部 1~2，L=18, R=16, T=34；每人抽2，每组恒为17签)
   - 全局合计：192 生 / 288 师 / 484 席位，保底 399 + 额外 85 = 484，最终分布 {1: 137, 2: 107, 3: 43, 4: 1}
2. 全部导师与学生姓名均为确定性雅致假名（is_simulated=True），绝不写入任何真实姓名。
3. 使用 --upgrade-demo 仅替换 is_demo=True 的旧演示活动，严禁触碰任何非演示正式活动或管理员账号。
"""
import argparse
from decimal import Decimal
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import (
    decrypt_access_code,
    encrypt_access_code,
    generate_access_code,
    hash_access_code,
    hash_password,
    utcnow,
)
from app.models.entities import (
    Activity,
    ActivityStatus,
    Admin,
    AuditLog,
    Direction,
    DrawRecord,
    Major,
    MajorDirection,
    Mentor,
    PoolTicket,
    PreAssignment,
    SimulationRun,
    Student,
    StudentDirectionTask,
)
from app.services.audit_service import log_audit
from app.services.draw_service import (
    assign_major_extra_quota,
    ensure_student_default_tasks,
    generate_pools_for_activity,
    perform_admin_makeup_draw,
)
from app.services.excel_service import (
    build_mentor_template_bytes,
    build_student_template_bytes,
    generate_anonymized_mentor_name,
)
from app.services.precheck_service import run_activity_precheck

# 严格对应《导师分配-力学、土木.xlsx》32 名土木导师 (职称, 专业分组) — 1组14人, 2组12人, 3组6人，全部 (1,1)
_CIVIL_ROWS: list[tuple[str, str]] = [
    ("教授", "2"), ("教授", "1"), ("教授", "2"), ("教授", "2"),
    ("教授", "2"), ("副教授", "1"), ("教授", "2"), ("副教授", "2"),
    ("教授", "1"), ("教授", "1"), ("教授", "2"), ("教授", "2"),
    ("教授", "2"), ("教授", "1"), ("教授", "3"), ("教授", "2"),
    ("研究员", "1"), ("教授", "2"), ("教授", "3"), ("教授", "1"),
    ("教授", "1"), ("教授", "1"), ("教授", "3"), ("副教授", "3"),
    ("教授", "1"), ("教授", "1"), ("教授", "1"), ("教授", "1"),
    ("教授", "1"), ("教授", "3"), ("教授", "3"), ("教授", "2"),
]

# 严格对应《导师分配-力学、土木.xlsx》15 名力学导师 (职称, 专业分组) — 1组5人, 2组5人, 3组5人，全部 (3,4)
_MECHANICS_ROWS: list[tuple[str, str]] = [
    ("副教授", "2"), ("副教授", "2"), ("副教授", "2"), ("副教授", "3"), ("副教授", "3"),
    ("教授", "1"), ("副教授", "3"), ("教授", "1"), ("教授", "3"), ("研究员", "2"),
    ("副教授", "3"), ("教授", "1"), ("讲师", "1"), ("副研究员", "1"), ("教授", "2"),
]

# 严格对应《导师分配-环境.xlsx》18 名环境导师 (职称, 专业分组) — 1组9人, 2组9人，全部 (1,2)
_ENV_ROWS: list[tuple[str, str]] = [
    ("教授", "1"), ("教授", "2"), ("教授", "1"), ("教授", "2"), ("教授", "2"), ("教授", "1"),
    ("教授", "1"), ("教授", "1"), ("教授", "2"), ("教授", "2"), ("教授", "2"), ("教授", "2"),
    ("教授", "1"), ("教授", "1"), ("教授", "2"), ("教授", "1"), ("教授", "1"), ("教授", "2"),
]


def export_static_templates() -> None:
    tpl_dir = ROOT.parent / "templates"
    tpl_dir.mkdir(parents=True, exist_ok=True)
    (tpl_dir / "学生名单导入模板.xlsx").write_bytes(build_student_template_bytes())
    (tpl_dir / "导师名单导入模板.xlsx").write_bytes(build_mentor_template_bytes())
    print(f"[templates] 已导出导入模板至: {tpl_dir}")


def ensure_admin(db: Session) -> Admin:
    admin = db.scalar(select(Admin).where(Admin.username == settings.INITIAL_ADMIN_USERNAME))
    if not admin:
        admin = Admin(
            username=settings.INITIAL_ADMIN_USERNAME,
            password_hash=hash_password(settings.INITIAL_ADMIN_PASSWORD),
            display_name=settings.INITIAL_ADMIN_DISPLAY_NAME,
            role="superadmin",
            is_active=True,
        )
        db.add(admin)
        db.flush()
        print(f"[admin] 已创建初始管理员账号: {admin.username}")
    else:
        print(f"[admin] 管理员账号已存在: {admin.username}")
    return admin


def reset_demo_activities_only(db: Session) -> None:
    """仅删除 is_demo=True 的历史演示活动，严禁触碰任何正式活动或管理员账号。"""
    demo_ids = list(db.scalars(select(Activity.id).where(Activity.is_demo.is_(True))).all())
    if not demo_ids:
        print("[upgrade-demo] 未发现旧演示活动。")
        return
    for model in (
        DrawRecord,
        PreAssignment,
        PoolTicket,
        StudentDirectionTask,
        Student,
        Mentor,
        MajorDirection,
        Major,
        Direction,
        SimulationRun,
        AuditLog,
    ):
        db.execute(delete(model).where(model.activity_id.in_(demo_ids)))
    db.execute(delete(Activity).where(Activity.id.in_(demo_ids)))
    db.commit()
    print(f"[upgrade-demo] 已安全清理 {len(demo_ids)} 个旧版演示活动（未触碰任何非演示正式数据）。")


def reset_test_database(db: Session) -> None:
    for model in (
        DrawRecord,
        PreAssignment,
        PoolTicket,
        StudentDirectionTask,
        Student,
        Mentor,
        MajorDirection,
        Major,
        Direction,
        SimulationRun,
        AuditLog,
        Activity,
    ):
        db.execute(delete(model))
    db.commit()
    print("[reset] 已清空测试库中的全部活动、签池、导师、学生及旧审计日志。")


def _seed_anonymized_mentors(db: Session, activity_id: int, dir_map: dict[str, Direction]) -> dict[str, list[Mentor]]:
    """生成与真实规模结构 100% 一致的 288 名全假名导师（含土木/力学/环境真实专业分组与职称结构）。"""
    layout = {
        "SW": ("水文与水资源测试院", [(33, 2, 3), (7, 2, 2), (6, 1, 1)]),
        "SD": ("水利水电测试院", [(85, 1, 2), (8, 1, 1)]),
        "GH": ("港口海岸与近海测试院", [(36, 2, 3), (4, 2, 2), (1, 1, 1)]),
        "AI": ("人工智能测试院", [(21, 1, 2)]),
        "TX": ("信息与通信测试院", [(1, 2, 2), (21, 1, 2)]),
    }
    created: dict[str, list[Mentor]] = {}
    for code, (college, groups) in layout.items():
        d = dir_map[code]
        idx = 1
        d_list: list[Mentor] = []
        for count, mn, mx in groups:
            for i_g in range(count):
                mc = f"SIM-{code}-{idx:03d}"
                title = "教授" if (mx >= 3 or i_g % 2 == 0) else "副教授"
                mt = Mentor(
                    activity_id=activity_id,
                    direction_id=d.id,
                    mentor_code=mc,
                    name=generate_anonymized_mentor_name(code, idx),
                    college=college,
                    title=title,
                    sub_group="",
                    min_students=mn,
                    max_students=mx,
                    weight=Decimal("1.0000"),
                    is_participating=True,
                    is_simulated=True,
                )
                db.add(mt)
                d_list.append(mt)
                idx += 1
        created[code] = d_list

    grouped_specs = [
        ("TM", "土木与交通测试院", _CIVIL_ROWS, 1, 1),
        ("LX", "力学与工程科学测试院", _MECHANICS_ROWS, 3, 4),
        ("HJ", "环境工程测试院", _ENV_ROWS, 1, 2),
    ]
    for code, college, rows, mn, mx in grouped_specs:
        d_obj = dir_map[code]
        m_list: list[Mentor] = []
        for idx, (title, sg) in enumerate(rows, start=1):
            mt = Mentor(
                activity_id=activity_id,
                direction_id=d_obj.id,
                mentor_code=f"SIM-{code}-{idx:03d}",
                name=generate_anonymized_mentor_name(code, idx),
                college=college,
                title=title,
                sub_group=sg,
                min_students=mn,
                max_students=mx,
                weight=Decimal("1.0000"),
                is_participating=True,
                is_simulated=True,
            )
            db.add(mt)
            m_list.append(mt)
        created[code] = m_list

    db.flush()
    return created


def seed_demo_activity(
    db: Session,
    admin: Admin,
    *,
    slug: str = "dayu-2026-demo",
    name: str = "2026年大禹学院本科生导师抽签（在线体验·假名脱敏）",
    publish: bool = True,
    add_civil_pre_assign: bool = False,
    complete_all: bool = False,
    print_test_accounts: bool = True,
) -> Activity:
    existing = db.scalar(select(Activity).where(Activity.public_slug == slug))
    if existing:
        print(f"[activity] 活动 {slug} 已存在（ID={existing.id}, 状态={existing.status.value}），跳过重复初始化。")
        return existing

    act = Activity(
        name=name,
        academic_year="2026-2027",
        description="面向水利类（98人）、电子信息类（39人）、土木工程（15人）、工程力学（23人）、环境工程（17人）共192名本科生的纯随机导师分配抽签（测试环境全部导师与学生均已使用拟真假名脱敏，人数、分组与上下限严格对应最终确认方案）。",
        rules_text=(
            "1. 本次抽签采用纯随机方式，不涉及志愿填报、导师反选或指定具体指导教师。\n"
            "2. 水利类（98人）在水文、水电、港航各抽 1 名（共 3 名）；电子信息类（39人）在人工智能、通信各抽 1 名（共 2 名）。\n"
            "3. 土木工程（15人）13 人抽 2 名、2 人抽 3 名（不同专业分组互斥，多抽资格由系统等概率随机或发布前管理员指定产生并锁定）；工程力学（23人）每人抽 2 名（不同专业分组互斥）；环境工程（17人）每人抽 2 名（两个专业分组各 1 名，跨组互斥）。\n"
            "4. 签池发布时生成唯一 SHA-256 封存承诺指纹；每次抽取均在服务端行锁事务内使用 CSPRNG 安全随机完成并写入防伪存证，一经抽出不可更改或重抽。"
        ),
        status=ActivityStatus.DRAFT,
        public_slug=slug,
        is_demo=True,
    )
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
    dir_map: dict[str, Direction] = {}
    for code, dname, aliases, order, mutex in dir_defs:
        d = Direction(
            activity_id=act.id,
            code=code,
            name=dname,
            sheet_aliases=aliases,
            sort_order=order,
            is_enabled=True,
            enforce_group_mutex=mutex,
        )
        db.add(d)
        dir_map[code] = d
    db.flush()

    major_defs = [
        ("SL", "水利类", "水利类（大禹拔尖人才培养班）", 1, [("SW", 1), ("SD", 1), ("GH", 1)]),
        ("DX", "电子信息类", "电子信息类（大禹拔尖人才培养班）", 2, [("AI", 1), ("TX", 1)]),
        ("TM", "土木工程", "土木工程（茅以升拔尖人才培养班）", 3, [("TM", 2)]),
        ("LX", "工程力学", "工程力学（徐芝纶拔尖人才培养班）", 4, [("LX", 2)]),
        ("HJ", "环境工程", "环境工程（大禹拔尖人才培养班）", 5, [("HJ", 2)]),
    ]
    major_map: dict[str, Major] = {}
    for code, mname, full_name, order, d_links in major_defs:
        m = Major(
            activity_id=act.id,
            code=code,
            name=mname,
            full_name=full_name,
            sort_order=order,
            is_enabled=True,
            extra_draw_per_student=1,
        )
        db.add(m)
        db.flush()
        for i, (dc, cnt) in enumerate(d_links, start=1):
            db.add(
                MajorDirection(
                    activity_id=act.id,
                    major_id=m.id,
                    direction_id=dir_map[dc].id,
                    default_draw_count=cnt,
                    sort_order=i,
                )
            )
        major_map[code] = m
    db.flush()

    _seed_anonymized_mentors(db, act.id, dir_map)

    fixed_demo_codes = {
        "202601001": "DAYU26SL",
        "202602001": "DAYU26DX",
        "202603001": "DAYU26TM",
        "202604001": "DAYU26LX",
        "202605001": "DAYU26HJ",
    }
    student_specs = [
        ("SL", "202601", 98, "水利", "大禹水利26"),
        ("DX", "202602", 39, "电信", "大禹电信26"),
        ("TM", "202603", 15, "土木", "茅以升土木26"),
        ("LX", "202604", 23, "力学", "徐芝纶力学26"),
        ("HJ", "202605", 17, "环境", "大禹环境26"),
    ]
    student_by_no: dict[str, Student] = {}
    for maj_code, prefix, count, label, cls_prefix in student_specs:
        maj = major_map[maj_code]
        for i in range(1, count + 1):
            sno = f"{prefix}{i:03d}"
            raw_code = fixed_demo_codes.get(sno, generate_access_code(8))
            st = Student(
                activity_id=act.id,
                major_id=maj.id,
                student_no=sno,
                name=f"[模拟]{label}学生{i:02d}",
                class_name=f"{cls_prefix}{(i - 1) // 25 + 1:02d}班",
                access_code_hash=hash_access_code(raw_code),
                access_code_cipher=encrypt_access_code(raw_code),
                is_simulated=True,
            )
            db.add(st)
            db.flush()
            ensure_student_default_tasks(db, st)
            student_by_no[sno] = st

    picked = assign_major_extra_quota(
        db,
        major_id=major_map["TM"].id,
        direction_id=dir_map["TM"].id,
        extra_count=2,
        extra_draw_per_student=1,
        mode="RANDOM",
        manual_student_ids=None,
        actor_id=admin.id,
        actor_name=admin.username,
    )
    major_map["TM"].extra_quota_locked = True
    print(f"[{slug}] 土木随机 3 抽锁定学生（仅额外抽签次数，不指定导师）: {[p['student_no'] for p in picked]}")

    # 依据学院最终确认规则：add_civil_pre_assign 参数保留仅为兼容历史调用签名，不再允许指定具体导师
    if add_civil_pre_assign:
        print(f"[{slug}] 依据最终规则已忽略指定具体导师请求。")

    pools = generate_pools_for_activity(
        db,
        activity_id=act.id,
        actor_id=admin.id,
        actor_name=admin.username,
    )
    total_tickets = sum(p["total"] for p in pools)
    print(
        f"[{slug}] 已生成签池总计 {total_tickets} 席, 封存指纹={act.pool_commitment_hash[:16]}... "
        f"{[(p['direction_name'], p['base'], p['extra'], p['total']) for p in pools]}"
    )

    check = run_activity_precheck(db, act.id)
    if not check["can_publish"]:
        raise RuntimeError(f"预检查未通过: {check}")

    if publish or complete_all:
        now = utcnow()
        act.status = ActivityStatus.ACTIVE
        act.published_at = now
        act.locked_at = now
        log_audit(
            db,
            activity_id=act.id,
            actor_type="ADMIN",
            actor_id=admin.id,
            actor_name=admin.username,
            action="ACTIVITY_PUBLISH",
            target_type="ACTIVITY",
            target_id=act.id,
            detail={
                "source": "seed_demo_v4_anonymized",
                "total_tickets": total_tickets,
                "pool_commitment_hash": act.pool_commitment_hash,
            },
        )
    db.commit()

    if complete_all:
        res = perform_admin_makeup_draw(
            db,
            activity_id=act.id,
            admin_id=admin.id,
            admin_name=admin.username,
        )
        act.status = ActivityStatus.ENDED
        db.commit()
        print(f"[{slug}] 已模拟完成全量抽签: drawn={res['drawn_count']}, errors={res['error_count']}")

    if print_test_accounts:
        print(f"\n=== {slug} 测试体验账号（V4 全假名脱敏数据 · 5专业/8方向/192生/288师/484席） ===")
        print(f"管理员: {admin.username} / {settings.INITIAL_ADMIN_PASSWORD}")
        for sno in ("202601001", "202602001", "202603001", "202604001", "202605001"):
            st = student_by_no.get(sno)
            if st:
                print(f"学生 {st.student_no} ({st.name}): 验证码 = {decrypt_access_code(st.access_code_cipher)}")

    return act


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--slug", default="dayu-2026-demo")
    parser.add_argument("--no-publish", action="store_true")
    parser.add_argument("--templates-only", action="store_true")
    parser.add_argument("--reset-test-env", action="store_true")
    parser.add_argument("--upgrade-demo", action="store_true")
    args = parser.parse_args()

    export_static_templates()
    if args.templates_only:
        return

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        admin = ensure_admin(db)
        if args.reset_test_env or args.upgrade_demo:
            if args.upgrade_demo:
                reset_demo_activities_only(db)
            else:
                reset_test_database(db)
            seed_demo_activity(
                db,
                admin,
                slug="dayu-2026-demo",
                name="2026年大禹学院本科生导师抽签（在线体验·假名脱敏）",
                publish=True,
                complete_all=False,
                print_test_accounts=True,
            )
            seed_demo_activity(
                db,
                admin,
                slug="dayu-2026-draft",
                name="2026年大禹学院本科生导师抽签（规则配置演练草稿）",
                publish=False,
                complete_all=False,
                print_test_accounts=False,
            )
            seed_demo_activity(
                db,
                admin,
                slug="dayu-2026-sample-done",
                name="2026年大禹学院本科生导师抽签（全量484组完成样本）",
                publish=True,
                complete_all=True,
                print_test_accounts=False,
            )
        else:
            seed_demo_activity(
                db,
                admin,
                slug=args.slug,
                publish=not args.no_publish,
                complete_all=False,
                print_test_accounts=True,
            )
    finally:
        db.close()


if __name__ == "__main__":
    main()
