"""Excel 导入与学术公文级排版导出服务。"""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from html.parser import HTMLParser
import io
import re
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decrypt_access_code, encrypt_access_code, generate_access_code, hash_access_code
from app.models.entities import (
    Activity,
    Direction,
    DrawRecord,
    Major,
    Mentor,
    Student,
    StudentDirectionTask,
)
from app.services.draw_service import (
    BusinessError,
    ensure_student_default_tasks,
    invalidate_activity_pools,
    sync_student_tasks_on_major_change,
)

_CN_TZ = timezone(timedelta(hours=8))


def _fmt_cn_time(dt: datetime | None = None) -> str:
    if dt is None:
        return datetime.now(_CN_TZ).strftime("%Y-%m-%d %H:%M:%S")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(_CN_TZ).strftime("%Y-%m-%d %H:%M:%S")

# 统一公文级表格样式
NAVY = "0B2E59"
LIGHT_NAVY = "EBF1F6"
ZEBRA = "F7F9FB"
BORDER_COLOR = "CBD5E1"
TITLE_FONT = Font(name="Microsoft YaHei", size=14, bold=True, color=NAVY)
SUBTITLE_FONT = Font(name="Microsoft YaHei", size=9.5, italic=False, color="475569")
HEADER_FONT = Font(name="Microsoft YaHei", size=10, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Microsoft YaHei", size=9.5, color="1E293B")
HEADER_FILL = PatternFill(start_color=NAVY, end_color=NAVY, fill_type="solid")
ZEBRA_FILL = PatternFill(start_color=ZEBRA, end_color=ZEBRA, fill_type="solid")
SUMMARY_FILL = PatternFill(start_color=LIGHT_NAVY, end_color=LIGHT_NAVY, fill_type="solid")
THIN_SIDE = Side(style="thin", color=BORDER_COLOR)
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)


def _display_width(text: Any) -> int:
    s = str(text or "")
    w = 0
    for ch in s:
        w += 2 if ord(ch) > 127 else 1
    return w


def _style_sheet(
    ws,
    title: str,
    subtitle: str,
    headers: list[str],
    rows: list[list[Any]],
    landscape: bool = True,
    center_cols: set[int] | None = None,
) -> None:
    ncols = len(headers)
    center_cols = center_cols or set()

    # 标题行
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    c1 = ws.cell(row=1, column=1, value=title)
    c1.font = TITLE_FONT
    c1.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    # 副标题行
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
    c2 = ws.cell(row=2, column=1, value=subtitle)
    c2.font = SUBTITLE_FONT
    c2.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 20

    # 表头
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=3, column=col_idx, value=h)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = CELL_BORDER
    ws.row_dimensions[3].height = 24

    # 数据行
    for r_idx, row in enumerate(rows, start=4):
        fill = ZEBRA_FILL if (r_idx % 2 == 1) else None
        for col_idx, val in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=col_idx, value=val)
            cell.font = BODY_FONT
            cell.border = CELL_BORDER
            if fill:
                cell.fill = fill
            align_h = "center" if col_idx in center_cols else "left"
            cell.alignment = Alignment(horizontal=align_h, vertical="center", wrap_text=True)
        ws.row_dimensions[r_idx].height = 20

    # 自适应列宽
    for col_idx in range(1, ncols + 1):
        max_w = _display_width(headers[col_idx - 1]) + 4
        for row in rows:
            if col_idx - 1 < len(row):
                max_w = max(max_w, _display_width(row[col_idx - 1]) + 3)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_w, 10), 42)

    ws.freeze_panes = "A4"
    ws.views.sheetView[0].showGridLines = True
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE if landscape else ws.ORIENTATION_PORTRAIT
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.print_title_rows = "1:3"


def _wb_to_bytes(wb: openpyxl.Workbook) -> bytes:
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _cell_str(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val).strip()


def _normalize_email_str(raw: str) -> str:
    if not raw:
        return ""
    return re.sub(r"\s*[；;,，\r\n]+\s*", "; ", raw.strip()).strip("; ").strip()


def _is_valid_email_list(normalized: str) -> bool:
    if not normalized:
        return True
    parts = [p.strip() for p in normalized.split(";") if p.strip()]
    return bool(parts) and all("@" in p and not p.startswith("@") and not p.endswith("@") for p in parts)


def _cell_int(val: Any, default: int = 0) -> int:
    if val is None or str(val).strip() == "":
        return default
    return int(round(float(str(val).strip())))


_ANON_SURNAMES = ["林", "沈", "顾", "陆", "苏", "周", "许", "叶", "程", "温", "纪", "贺", "唐", "傅", "萧", "韩"]
_ANON_MID = ["慕", "清", "景", "怀", "知", "云", "安", "泽", "明", "思"]
_ANON_END = ["澜", "珩", "澈", "曜", "瑾", "翊", "宸", "川", "远", "宁", "轩", "源", "帆", "行", "霖", "章"]
_ANON_DIR_OFFSET = {"SW": 0, "SD": 70, "GH": 190, "AI": 260, "TX": 310, "TM": 360, "LX": 430, "HJ": 480}


def generate_anonymized_mentor_name(direction_code: str, seq_num: int) -> str:
    """生成确定性、雅致且互不重复的测试脱敏假名（严禁泄露真实教师姓名）。"""
    offset = _ANON_DIR_OFFSET.get(direction_code.upper(), sum(ord(c) for c in direction_code) % 500)
    idx = (offset + max(0, seq_num - 1)) % (len(_ANON_SURNAMES) * len(_ANON_MID) * len(_ANON_END))
    s = _ANON_SURNAMES[idx % len(_ANON_SURNAMES)]
    m = _ANON_MID[(idx // len(_ANON_SURNAMES)) % len(_ANON_MID)]
    e = _ANON_END[(idx // (len(_ANON_SURNAMES) * len(_ANON_MID))) % len(_ANON_END)]
    return f"{s}{m}{e}"


def _source_label(source_value: str) -> str:
    if source_value == "PRE_ASSIGNED":
        return "定向备案"
    if source_value == "ADMIN_MAKEUP":
        return "管理员补抽"
    return "学生在线"


def build_student_template_bytes() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "学生名单"
    headers = ["学号", "姓名", "专业", "班级", "个人验证码(可选)"]
    rows = [
        ["202601001", "示例学生甲", "水利类", "大禹水利2601", ""],
        ["202602001", "示例学生乙", "电子信息类", "大禹电信2601", ""],
        ["202603001", "示例学生丙", "土木工程", "茅以升土木2601", ""],
        ["202604001", "示例学生丁", "工程力学", "徐芝纶力学2601", ""],
        ["202605001", "示例学生戊", "环境工程", "大禹环境2601", ""],
    ]
    _style_sheet(
        ws,
        "河海大学大禹学院本科生导师抽签 — 学生名单导入模板",
        "说明：第4行起为示例数据，导入前请替换为真实名单。学号、姓名、专业为必填项；专业名称需与系统配置的“专业名称”一致；验证码留空可导入后批量生成。",
        headers,
        rows,
        center_cols={1, 3, 4, 5},
    )
    return _wb_to_bytes(wb)


def build_mentor_template_bytes() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "导师名单"
    headers = ["导师编号", "导师方向", "姓名", "所属学院", "职称", "专业分组(可选)", "最少分配数量", "最多分配数量", "抽签权重", "是否参与"]
    rows = [
        ["SW-001", "水文", "示例导师甲", "水文院", "教授", "", 2, 3, 1, "是"],
        ["TM-001", "土木", "示例导师乙", "土木院", "教授", "1", 1, 1, 1, "是"],
        ["LX-001", "力学", "示例导师丙", "力学院", "教授", "2", 3, 4, 1, "是"],
        ["HJ-001", "环境", "示例导师丁", "环境院", "教授", "1", 1, 2, 1, "是"],
    ]
    _style_sheet(
        ws,
        "河海大学大禹学院本科生导师抽签 — 导师名单导入模板",
        "说明：导师编号全局唯一；导师方向需与系统配置方向名称一致；专业分组填 1/2/3（留空表示不限制跨组互斥）；严格按最少/最多分配数量读取。",
        headers,
        rows,
        center_cols={1, 2, 5, 6, 7, 8, 9, 10},
    )
    return _wb_to_bytes(wb)


def _match_direction_by_sheet(sheet_name: str, directions: list[Direction]) -> Direction | None:
    s = sheet_name.strip()
    if not s or s.lower().startswith("sheet"):
        return None
    for d in directions:
        if s == d.name or s == d.code:
            return d
        aliases = [a.strip() for a in (d.sheet_aliases or "").replace("，", ",").split(",") if a.strip()]
        if s in aliases:
            return d
    for d in directions:
        if d.name in s or s in d.name:
            return d
    return None


def import_raw_mentors_excel(
    db: Session,
    *,
    activity_id: int,
    file_bytes: bytes,
    is_simulated: bool = False,
    anonymize_names: bool = False,
) -> dict[str, Any]:
    """智能识别多工作表原始导师 Excel（水文/水电/港航/通信/智能/土木/力学/环境），严格逐人读取 min/max。

    支持：
    - 跨方向与同方向不同学院同名导师独立编号识别，互不覆盖；
    - 重复导入同一工作表原地幂等更新，避免产生重复记录；
    - 统计各专业分组人数与上下限汇总及预览样本（供 dry_run=true 预览弹窗使用）。
    """
    directions = db.scalars(
        select(Direction).where(Direction.activity_id == activity_id).order_by(Direction.sort_order, Direction.id)
    ).all()
    if not directions:
        raise ValueError("当前活动尚未配置任何导师方向，请先配置方向")

    existing_all = db.scalars(select(Mentor).where(Mentor.activity_id == activity_id)).all()
    used_codes_global: set[str] = {m.mentor_code for m in existing_all}
    existing_by_code: dict[str, Mentor] = {m.mentor_code: m for m in existing_all}
    existing_by_dir_name_college: dict[tuple[int, str, str], Mentor] = {
        (m.direction_id, m.name.strip(), m.college.strip()): m for m in existing_all
    }

    def _allocate_unique_code(prefix: str, preferred_seq: int) -> str:
        cand = f"{prefix}-{preferred_seq:03d}"
        if cand not in used_codes_global:
            used_codes_global.add(cand)
            return cand
        seq = max(1, preferred_seq + 1)
        while f"{prefix}-{seq:03d}" in used_codes_global:
            seq += 1
        final_code = f"{prefix}-{seq:03d}"
        used_codes_global.add(final_code)
        return final_code

    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
    summary: dict[str, Any] = {
        "created": 0,
        "updated": 0,
        "duplicate_in_file": 0,
        "skipped_sheets": [],
        "directions": {},
        "group_summary": {},
        "preview_rows": [],
        "errors": [],
    }
    affected_dir_ids: list[int] = []

    for sheet_name in wb.sheetnames:
        direction = _match_direction_by_sheet(sheet_name, directions)
        if not direction:
            summary["skipped_sheets"].append(sheet_name)
            continue

        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue

        # 定位表头行
        header_idx = 0
        headers: dict[str, int] = {}
        for i, r in enumerate(rows[:5]):
            vals = [_cell_str(x) for x in r]
            if any("姓名" in v for v in vals):
                header_idx = i
                for col_i, h in enumerate(vals):
                    headers[h] = col_i
                break

        def find_col(*keywords: str) -> int | None:
            for h, idx in headers.items():
                if any(k in h for k in keywords):
                    return idx
            return None

        col_seq = find_col("序号", "编号")
        col_college = find_col("学院", "单位")
        col_name = find_col("姓名")
        col_title = find_col("职称")
        col_group = find_col("专业分组", "分组", "组别")
        col_min = find_col("最少", "最低", "min")
        col_max = find_col("最多", "最高", "max")
        col_email = find_col("邮箱", "邮件", "email", "e-mail")
        col_phone = find_col("手机", "电话", "联系方式")

        if col_name is None or col_min is None or col_max is None:
            summary["errors"].append(f"工作表「{sheet_name}」缺少必要列（姓名/最少分配数量/最多分配数量）")
            continue

        dir_count = 0
        seen_in_sheet: set[tuple[str, str]] = set()
        used_codes_in_sheet: set[str] = set()
        group_stats: dict[str, dict[str, int]] = {}
        has_sub_group = False

        for row_num, r in enumerate(rows[header_idx + 1 :], start=header_idx + 2):
            name = _cell_str(r[col_name]) if col_name < len(r) else ""
            if not name:
                continue
            seq_raw = _cell_str(r[col_seq]) if col_seq is not None and col_seq < len(r) else str(dir_count + 1)
            college = _cell_str(r[col_college]) if col_college is not None and col_college < len(r) else ""
            title = _cell_str(r[col_title]) if col_title is not None and col_title < len(r) else ""
            sub_group = _cell_str(r[col_group]) if col_group is not None and col_group < len(r) else ""
            raw_email = _normalize_email_str(_cell_str(r[col_email])) if col_email is not None and col_email < len(r) else ""
            raw_phone = _cell_str(r[col_phone]) if col_phone is not None and col_phone < len(r) else ""
            if sub_group:
                has_sub_group = True
            try:
                mn = _cell_int(r[col_min], 1)
                mx = _cell_int(r[col_max], mn)
            except ValueError:
                summary["errors"].append(f"「{sheet_name}」第{row_num}行「{name}」数量格式错误")
                continue
            if mn < 0 or mx < mn:
                summary["errors"].append(f"「{sheet_name}」第{row_num}行「{name}」上下限非法: {mn}~{mx}")
                continue

            dup_key = (name.strip(), college.strip())
            if dup_key in seen_in_sheet:
                summary["duplicate_in_file"] += 1
                summary["errors"].append(f"「{sheet_name}」第{row_num}行检测到同院同名重复记录：{college} - {name}")
            seen_in_sheet.add(dup_key)

            seq_int = int(seq_raw) if seq_raw.isdigit() else (dir_count + 1)
            save_name = generate_anonymized_mentor_name(direction.code, seq_int) if anonymize_names else name
            save_college = f"{direction.name}测试院系" if anonymize_names else college
            save_sim = True if anonymize_names else is_simulated

            # 匹配已有导师：
            # 1) 非脱敏模式下优先按 (direction_id, name, college) 幂等更新，确保不同学院同名导师绝不互相覆盖
            # 2) 否则检查序号编号是否已存在且未在本文件冲突
            existing: Mentor | None = None
            cand_code = f"{direction.code}-{seq_int:03d}" if seq_raw.isdigit() else (seq_raw or f"{direction.code}-{dir_count + 1:03d}")
            if not anonymize_names:
                existing = existing_by_dir_name_college.get((direction.id, save_name.strip(), save_college.strip()))
                if existing is None and cand_code in existing_by_code and cand_code not in used_codes_in_sheet:
                    owner = existing_by_code[cand_code]
                    if owner.direction_id == direction.id and owner.name.strip() == save_name.strip() and owner.college.strip() == save_college.strip():
                        existing = owner
            else:
                if cand_code in existing_by_code and cand_code not in used_codes_in_sheet:
                    existing = existing_by_code[cand_code]

            if existing:
                action_label = "更新"
                save_code = existing.mentor_code
                used_codes_in_sheet.add(save_code)
                existing.direction_id = direction.id
                existing.name = save_name
                existing.college = save_college
                existing.title = title
                existing.sub_group = sub_group
                existing.min_students = mn
                existing.max_students = mx
                if raw_email:
                    existing.email = raw_email
                if raw_phone:
                    existing.phone = raw_phone
                existing.is_participating = True
                existing.is_simulated = save_sim
                existing_by_dir_name_college[(direction.id, save_name.strip(), save_college.strip())] = existing
                summary["updated"] += 1
            else:
                action_label = "新增"
                if seq_raw.isdigit() and cand_code not in used_codes_global and cand_code not in used_codes_in_sheet:
                    save_code = cand_code
                    used_codes_global.add(save_code)
                elif not seq_raw.isdigit() and cand_code and cand_code not in used_codes_global and cand_code not in used_codes_in_sheet:
                    save_code = cand_code
                    used_codes_global.add(save_code)
                else:
                    save_code = _allocate_unique_code(direction.code, seq_int)
                used_codes_in_sheet.add(save_code)
                mt = Mentor(
                    activity_id=activity_id,
                    direction_id=direction.id,
                    mentor_code=save_code,
                    name=save_name,
                    college=save_college,
                    title=title,
                    sub_group=sub_group,
                    min_students=mn,
                    max_students=mx,
                    email=raw_email,
                    phone=raw_phone,
                    weight=Decimal("1.0000"),
                    is_participating=True,
                    is_simulated=save_sim,
                )
                db.add(mt)
                existing_by_code[save_code] = mt
                existing_by_dir_name_college[(direction.id, save_name.strip(), save_college.strip())] = mt
                summary["created"] += 1

            g_key = f"{sub_group}组" if sub_group else "未分组"
            gs = group_stats.setdefault(g_key, {"count": 0, "min_sum": 0, "max_sum": 0})
            gs["count"] += 1
            gs["min_sum"] += mn
            gs["max_sum"] += mx

            if len(summary["preview_rows"]) < 12:
                summary["preview_rows"].append({
                    "action": action_label,
                    "mentor_code": save_code,
                    "direction_name": direction.name,
                    "name": save_name,
                    "college": save_college,
                    "title": title,
                    "sub_group": sub_group or "—",
                    "quota": f"{mn}~{mx}",
                })
            dir_count += 1

        if has_sub_group:
            direction.enforce_group_mutex = True
        if dir_count > 0:
            affected_dir_ids.append(direction.id)
        summary["directions"][direction.name] = dir_count
        if group_stats:
            summary["group_summary"][direction.name] = dict(sorted(group_stats.items()))

    wb.close()
    if affected_dir_ids:
        invalidate_activity_pools(db, activity_id, affected_dir_ids)
    db.flush()
    return summary


def import_template_mentors_excel(
    db: Session,
    *,
    activity_id: int,
    file_bytes: bytes,
    is_simulated: bool = False,
    anonymize_names: bool = False,
) -> dict[str, Any]:
    directions = db.scalars(select(Direction).where(Direction.activity_id == activity_id)).all()
    dir_lookup = {}
    for d in directions:
        dir_lookup[d.name] = d
        dir_lookup[d.code] = d

    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    wb.close()

    header_idx = 0
    headers: dict[str, int] = {}
    for i, r in enumerate(rows[:6]):
        vals = [_cell_str(x) for x in r]
        if any("导师编号" in v or "姓名" in v for v in vals):
            header_idx = i
            headers = {h: idx for idx, h in enumerate(vals)}
            break

    def col(*keys: str) -> int | None:
        for h, idx in headers.items():
            if any(k in h for k in keys):
                return idx
        return None

    c_code = col("导师编号", "编号")
    c_dir = col("方向")
    c_name = col("姓名")
    c_college = col("学院", "单位")
    c_title = col("职称")
    c_group = col("专业分组", "分组", "组别")
    c_min = col("最少", "最低")
    c_max = col("最多", "最高")
    c_weight = col("权重")
    c_part = col("参与")

    if c_code is None or c_dir is None or c_name is None or c_min is None or c_max is None:
        raise ValueError("模板缺少必填列：导师编号、导师方向、姓名、最少分配数量、最多分配数量")

    created = updated = dup_in_file = 0
    errors: list[str] = []
    seen_codes: set[str] = set()
    dir_counts: dict[str, int] = {}
    affected_dir_ids: set[int] = set()
    preview_rows: list[dict[str, Any]] = []
    for row_num, r in enumerate(rows[header_idx + 1 :], start=header_idx + 2):
        code = _cell_str(r[c_code]) if c_code < len(r) else ""
        name = _cell_str(r[c_name]) if c_name < len(r) else ""
        dir_key = _cell_str(r[c_dir]) if c_dir < len(r) else ""
        if not code and not name:
            continue
        if not code or not name:
            errors.append(f"第{row_num}行缺少导师编号或姓名")
            continue
        if code in seen_codes:
            dup_in_file += 1
            errors.append(f"第{row_num}行文件内导师编号重复：{code}")
            continue
        seen_codes.add(code)
        direction = dir_lookup.get(dir_key)
        if not direction:
            errors.append(f"第{row_num}行导师方向「{dir_key}」不存在")
            continue
        try:
            mn = _cell_int(r[c_min], 1)
            mx = _cell_int(r[c_max], mn)
            wt = Decimal(_cell_str(r[c_weight]) or "1") if c_weight is not None and c_weight < len(r) else Decimal("1")
        except Exception:
            errors.append(f"第{row_num}行数值格式错误")
            continue
        if mn < 0 or mx < mn or wt <= 0:
            errors.append(f"第{row_num}行上下限或权重非法")
            continue
        part_raw = _cell_str(r[c_part]) if c_part is not None and c_part < len(r) else "是"
        is_part = part_raw not in ("否", "0", "false", "False", "N", "n")
        college = _cell_str(r[c_college]) if c_college is not None and c_college < len(r) else ""
        title = _cell_str(r[c_title]) if c_title is not None and c_title < len(r) else ""
        sub_group = _cell_str(r[c_group]) if c_group is not None and c_group < len(r) else ""
        if sub_group:
            direction.enforce_group_mutex = True

        save_name = generate_anonymized_mentor_name(direction.code, row_num) if anonymize_names else name
        save_college = f"{direction.name}测试院系" if anonymize_names else college
        save_sim = True if anonymize_names else is_simulated

        existing = db.scalar(
            select(Mentor).where(Mentor.activity_id == activity_id, Mentor.mentor_code == code)
        )
        if existing:
            action_label = "更新"
            affected_dir_ids.add(existing.direction_id)
            existing.direction_id = direction.id
            existing.name = save_name
            existing.college = save_college
            existing.title = title
            existing.sub_group = sub_group
            existing.min_students = mn
            existing.max_students = mx
            existing.weight = wt
            existing.is_participating = is_part
            existing.is_simulated = save_sim
            updated += 1
        else:
            action_label = "新增"
            db.add(
                Mentor(
                    activity_id=activity_id,
                    direction_id=direction.id,
                    mentor_code=code,
                    name=save_name,
                    college=save_college,
                    title=title,
                    sub_group=sub_group,
                    min_students=mn,
                    max_students=mx,
                    weight=wt,
                    is_participating=is_part,
                    is_simulated=save_sim,
                )
            )
            created += 1
        affected_dir_ids.add(direction.id)
        dir_counts[direction.name] = dir_counts.get(direction.name, 0) + 1
        if len(preview_rows) < 12:
            preview_rows.append({
                "action": action_label,
                "mentor_code": code,
                "direction_name": direction.name,
                "name": save_name,
                "college": save_college,
                "title": title,
                "sub_group": sub_group or "—",
                "quota": f"{mn}~{mx}",
            })

    if affected_dir_ids:
        invalidate_activity_pools(db, activity_id, affected_dir_ids)
    db.flush()
    return {
        "created": created,
        "updated": updated,
        "duplicate_in_file": dup_in_file,
        "directions": dir_counts,
        "preview_rows": preview_rows,
        "errors": errors,
    }


class _HtmlTableParser(HTMLParser):
    """解析 WPS / 教务系统导出的 HTML 格式 .xls 表格。"""

    def __init__(self):
        super().__init__()
        self.rows: list[list[str]] = []
        self._cur_row: list[str] | None = None
        self._cur_cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs) -> None:
        t = tag.lower()
        if t == "tr":
            self._cur_row = []
        elif t in ("td", "th") and self._cur_row is not None:
            self._cur_cell = []

    def handle_data(self, data: str) -> None:
        if self._cur_cell is not None:
            self._cur_cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("td", "th") and self._cur_row is not None and self._cur_cell is not None:
            self._cur_row.append("".join(self._cur_cell).strip())
            self._cur_cell = None
        elif t == "tr" and self._cur_row is not None:
            if any(x != "" for x in self._cur_row):
                self.rows.append(self._cur_row)
            self._cur_row = None


def _read_tabular_rows(file_bytes: bytes) -> list[tuple[Any, ...]]:
    """同时兼容标准 .xlsx 与 WPS/教务导出的 HTML .xls 文件。"""
    stripped = file_bytes.lstrip()
    if stripped.startswith(b"<"):
        text = None
        for enc in ("utf-8-sig", "utf-8", "gb18030"):
            try:
                text = file_bytes.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            text = file_bytes.decode("utf-8", errors="ignore")
        parser = _HtmlTableParser()
        parser.feed(text)
        return [tuple(r) for r in parser.rows]

    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    return rows


_MAJOR_KEYWORD_ALIASES: list[tuple[tuple[str, ...], tuple[str, ...]]] = [
    (("水利",), ("水利类", "水利")),
    (("电子信息", "电信"), ("电子信息类", "电信", "电子信息")),
    (("土木",), ("土木工程", "土木")),
    (("力学",), ("工程力学", "力学")),
    (("环工", "环境"), ("环境工程", "环境")),
]


def _resolve_major_from_text(maj_key: str, majors: list[Major], major_lookup: dict[str, Major]) -> Major | None:
    key = (maj_key or "").strip()
    if not key:
        return None
    if key in major_lookup:
        return major_lookup[key]
    for mk, mv in major_lookup.items():
        if mk and (mk in key or key in mk):
            return mv
    for src_keys, dst_keys in _MAJOR_KEYWORD_ALIASES:
        if any(sk in key for sk in src_keys):
            for m in majors:
                if any(dk in m.name or dk in (m.full_name or "") for dk in dst_keys):
                    return m
    return None


def import_students_excel(
    db: Session,
    *,
    activity_id: int,
    file_bytes: bytes,
    is_simulated: bool = False,
) -> dict[str, Any]:
    majors = db.scalars(select(Major).where(Major.activity_id == activity_id)).all()
    major_lookup: dict[str, Major] = {}
    for m in majors:
        major_lookup[m.name] = m
        major_lookup[m.code] = m
        if m.full_name:
            major_lookup[m.full_name] = m

    rows = _read_tabular_rows(file_bytes)

    header_idx = 0
    headers: dict[str, int] = {}
    for i, r in enumerate(rows[:6]):
        vals = [_cell_str(x) for x in r]
        if any("学号" in v for v in vals):
            header_idx = i
            headers = {h: idx for idx, h in enumerate(vals)}
            break

    def col(*keys: str) -> int | None:
        for h, idx in headers.items():
            if any(k in h for k in keys):
                return idx
        return None

    c_no = col("学号")
    c_name = col("姓名")
    c_major = col("专业")
    c_class = col("班级")
    c_code = col("验证码")
    c_phone = col("手机", "电话")
    c_email = col("邮箱", "邮件", "email", "Email")

    if c_no is None or c_name is None or (c_major is None and c_class is None):
        raise ValueError("模板缺少必填列：学号、姓名，以及专业或班级（至少其一）")

    created = updated = dup_in_file = 0
    errors: list[str] = []
    seen_snos: set[str] = set()
    major_counts: dict[str, int] = {}
    preview_rows: list[dict[str, Any]] = []
    for row_num, r in enumerate(rows[header_idx + 1 :], start=header_idx + 2):
        sno = _cell_str(r[c_no]) if c_no < len(r) else ""
        name = _cell_str(r[c_name]) if c_name < len(r) else ""
        maj_key = _cell_str(r[c_major]) if c_major is not None and c_major < len(r) else ""
        cls_name = _cell_str(r[c_class]) if c_class is not None and c_class < len(r) else ""
        if not sno and not name:
            continue
        if not sno or not name or (not maj_key and not cls_name):
            errors.append(f"第{row_num}行缺少学号、姓名或专业/班级")
            continue
        if sno in seen_snos:
            dup_in_file += 1
            errors.append(f"第{row_num}行文件内学号重复：{sno}")
            continue
        seen_snos.add(sno)

        major = _resolve_major_from_text(maj_key, majors, major_lookup) or _resolve_major_from_text(cls_name, majors, major_lookup)
        if not major:
            errors.append(f"第{row_num}行无法识别专业「{maj_key or cls_name}」")
            continue

        raw_phone = _cell_str(r[c_phone]) if c_phone is not None and c_phone < len(r) else ""
        raw_email = _cell_str(r[c_email]) if c_email is not None and c_email < len(r) else ""
        raw_code = _cell_str(r[c_code]).upper() if c_code is not None and c_code < len(r) else ""
        if not raw_code and c_phone is not None and c_phone < len(r):
            phone_str = raw_phone
            digits = re.sub(r"\D+", "", phone_str)
            if digits:
                if len(digits) < 4:
                    errors.append(f"第{row_num}行手机号不足 4 位，无法提取后四位登录码")
                    continue
                raw_code = digits[-4:]
            elif phone_str:
                if len(phone_str) < 4:
                    errors.append(f"第{row_num}行手机号不足 4 位，无法提取后四位登录码")
                    continue
                raw_code = phone_str[-4:].upper()

        existing = db.scalar(
            select(Student).where(Student.activity_id == activity_id, Student.student_no == sno)
        )
        if existing:
            action_label = "更新"
            if existing.major_id != major.id:
                try:
                    sync_student_tasks_on_major_change(db, existing, major.id)
                except BusinessError as exc:
                    errors.append(f"第{row_num}行：{exc.message}")
                    continue
            else:
                ensure_student_default_tasks(db, existing)
            existing.name = name
            existing.class_name = cls_name
            if raw_phone:
                existing.phone = raw_phone
            if raw_email:
                existing.email = raw_email
            if raw_code:
                existing.access_code_hash = hash_access_code(raw_code)
                existing.access_code_cipher = encrypt_access_code(raw_code)
            existing.is_simulated = is_simulated
            updated += 1
        else:
            action_label = "新增"
            code = raw_code or generate_access_code(8)
            st = Student(
                activity_id=activity_id,
                major_id=major.id,
                student_no=sno,
                name=name,
                class_name=cls_name,
                phone=raw_phone,
                email=raw_email,
                access_code_hash=hash_access_code(code),
                access_code_cipher=encrypt_access_code(code),
                is_simulated=is_simulated,
            )
            db.add(st)
            db.flush()
            ensure_student_default_tasks(db, st)
            created += 1

        major_counts[major.name] = major_counts.get(major.name, 0) + 1
        if len(preview_rows) < 12:
            preview_rows.append({
                "action": action_label,
                "student_no": sno,
                "name": name,
                "major_name": major.name,
                "class_name": cls_name or "—",
                "has_code": bool(raw_code),
            })

    if created > 0 or updated > 0:
        # 学生名单变更可能改变各方向需求总数 T，统一失效签池与活动指纹等待重新生成
        invalidate_activity_pools(db, activity_id)

    db.flush()
    return {
        "created": created,
        "updated": updated,
        "duplicate_in_file": dup_in_file,
        "majors": major_counts,
        "preview_rows": preview_rows,
        "errors": errors,
    }


def export_student_codes_excel(db: Session, activity: Activity) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "登录凭证分发单"
    students = db.scalars(
        select(Student).where(Student.activity_id == activity.id, Student.is_active.is_(True)).order_by(Student.major_id, Student.student_no)
    ).all()
    majors = {m.id: m for m in db.scalars(select(Major).where(Major.activity_id == activity.id)).all()}
    headers = ["序号", "学号", "姓名", "专业", "班级", "个人专属验证码", "数据标记"]
    rows = []
    for i, s in enumerate(students, start=1):
        rows.append([
            i,
            s.student_no,
            s.name,
            majors[s.major_id].name if s.major_id in majors else "",
            s.class_name,
            decrypt_access_code(s.access_code_cipher),
            "模拟" if s.is_simulated else "正式",
        ])
    _style_sheet(
        ws,
        f"{activity.name} — 学生登录凭证分发单",
        f"导出时间：{_fmt_cn_time()}  |  总人数：{len(rows)}  |  请妥善保管并按学生本人私密分发，严禁公开张贴。",
        headers,
        rows,
        landscape=False,
        center_cols={1, 2, 4, 6, 7},
    )
    return _wb_to_bytes(wb)


def export_report_excel(db: Session, activity: Activity, report_type: str) -> tuple[str, bytes]:
    """生成 6 大公文级排版结果报表。"""
    now_str = _fmt_cn_time()
    majors = db.scalars(
        select(Major).where(Major.activity_id == activity.id).order_by(Major.sort_order, Major.id)
    ).all()
    directions = db.scalars(
        select(Direction).where(Direction.activity_id == activity.id).order_by(Direction.sort_order, Direction.id)
    ).all()
    students = db.scalars(
        select(Student).where(Student.activity_id == activity.id, Student.is_active.is_(True)).order_by(Student.major_id, Student.student_no)
    ).all()
    mentors = db.scalars(
        select(Mentor).where(Mentor.activity_id == activity.id).order_by(Mentor.direction_id, Mentor.mentor_code)
    ).all()
    tasks = db.scalars(select(StudentDirectionTask).where(StudentDirectionTask.activity_id == activity.id)).all()
    records = db.scalars(
        select(DrawRecord).where(DrawRecord.activity_id == activity.id).order_by(DrawRecord.created_at, DrawRecord.id)
    ).all()

    major_map = {m.id: m for m in majors}
    dir_map = {d.id: d for d in directions}
    student_map = {s.id: s for s in students}
    mentor_map = {m.id: m for m in mentors}

    recs_by_student: dict[int, list[DrawRecord]] = {}
    recs_by_mentor: dict[int, list[DrawRecord]] = {}
    for rec in records:
        recs_by_student.setdefault(rec.student_id, []).append(rec)
        recs_by_mentor.setdefault(rec.mentor_id, []).append(rec)

    tasks_by_student: dict[int, list[StudentDirectionTask]] = {}
    for t in tasks:
        tasks_by_student.setdefault(t.student_id, []).append(t)

    wb = openpyxl.Workbook()

    if report_type == "students-summary":
        ws = wb.active
        ws.title = "学生导师分配总表"
        headers = ["序号", "学号", "姓名", "专业", "应抽人数", "已抽人数", "完成状态", "分配导师详情"]
        rows = []
        for i, s in enumerate(students, start=1):
            st_tasks = tasks_by_student.get(s.id, [])
            req = sum(t.required_count for t in st_tasks)
            comp = sum(t.completed_count for t in st_tasks)
            status = "已完成" if comp >= req and req > 0 else ("部分完成" if comp > 0 else "未开始")
            detail_parts = []
            for rec in sorted(recs_by_student.get(s.id, []), key=lambda x: (x.direction_id, x.draw_seq)):
                d = dir_map.get(rec.direction_id)
                mt = mentor_map.get(rec.mentor_id)
                if d and mt:
                    src_tag = "·定向备案" if rec.source.value == "PRE_ASSIGNED" else ""
                    grp_tag = f"/{mt.sub_group}组" if mt.sub_group else ""
                    mail_tag = f"/{mt.email}" if mt.email else ""
                    detail_parts.append(f"[{d.name}{src_tag}] {mt.name}（{mt.title}/{mt.college}{grp_tag}{mail_tag}）")
            rows.append([i, s.student_no, s.name, major_map[s.major_id].name if s.major_id in major_map else "", req, comp, status, "；".join(detail_parts)])
        _style_sheet(ws, f"{activity.name} — 学生导师分配总表", f"导出时间：{now_str}  |  学生总数：{len(students)}  |  已建立关系：{len(records)} 组", headers, rows, center_cols={1, 2, 4, 5, 6, 7})
        return "学生导师分配总表.xlsx", _wb_to_bytes(wb)

    if report_type == "by-major":
        first = True
        for maj in majors:
            ws = wb.active if first else wb.create_sheet()
            first = False
            ws.title = maj.name[:30]
            maj_students = [s for s in students if s.major_id == maj.id]
            # 确定该专业出现的方向
            used_dirs = [d for d in directions if any(t.direction_id == d.id for s in maj_students for t in tasks_by_student.get(s.id, []))]
            headers = ["序号", "学号", "姓名", "班级", "完成状态"] + [f"{d.name}导师" for d in used_dirs]
            rows = []
            for i, s in enumerate(maj_students, start=1):
                st_tasks = tasks_by_student.get(s.id, [])
                req = sum(t.required_count for t in st_tasks)
                comp = sum(t.completed_count for t in st_tasks)
                status = "已完成" if comp >= req and req > 0 else ("部分完成" if comp > 0 else "未开始")
                row = [i, s.student_no, s.name, s.class_name, status]
                for d in used_dirs:
                    ds_recs = [r for r in recs_by_student.get(s.id, []) if r.direction_id == d.id]
                    names = []
                    for r in ds_recs:
                        mt = mentor_map.get(r.mentor_id)
                        if not mt:
                            continue
                        extra = f"{mt.title}/{mt.email}" if mt.email else mt.title
                        names.append(f"{mt.name}({extra})")
                    row.append("、".join(names))
                rows.append(row)
            _style_sheet(ws, f"{activity.name} — {maj.full_name or maj.name}导师分配表", f"导出时间：{now_str}  |  本专业人数：{len(maj_students)}", headers, rows, center_cols={1, 2, 4, 5})
        return "各专业导师分配表.xlsx", _wb_to_bytes(wb)

    if report_type == "mentor-students":
        ws = wb.active
        ws.title = "导师指导学生名单"
        headers = ["序号", "导师编号", "导师姓名", "导师方向", "所属学院", "职称", "导师邮箱", "已分配人数", "指导学生明细"]
        rows = []
        for i, mt in enumerate(mentors, start=1):
            m_recs = recs_by_mentor.get(mt.id, [])
            st_labels = []
            for rec in m_recs:
                st = student_map.get(rec.student_id)
                maj = major_map.get(rec.major_id)
                if st:
                    extras = [maj.name if maj else ""]
                    if st.class_name:
                        extras.append(st.class_name)
                    if st.phone:
                        extras.append(st.phone)
                    if st.email:
                        extras.append(st.email)
                    st_labels.append(f"{st.name}({st.student_no}/{'/'.join(x for x in extras if x)})")
            rows.append([
                i,
                mt.mentor_code,
                mt.name,
                dir_map[mt.direction_id].name if mt.direction_id in dir_map else "",
                mt.college,
                mt.title,
                mt.email or "",
                len(m_recs),
                "、".join(st_labels),
            ])
        _style_sheet(ws, f"{activity.name} — 导师指导学生名单", f"导出时间：{now_str}  |  导师总数：{len(mentors)}  |  关系总数：{len(records)}", headers, rows, center_cols={1, 2, 4, 6, 8})
        return "导师指导学生名单.xlsx", _wb_to_bytes(wb)

    if report_type == "mentor-workload":
        ws = wb.active
        ws.title = "导师工作量统计表"
        headers = ["序号", "导师编号", "姓名", "方向", "学院", "职称", "电子邮箱", "专业分组", "最低人数", "最高人数", "权重", "签池获签", "已分配", "是否达标"]
        rows = []
        for i, mt in enumerate(mentors, start=1):
            assigned = len(recs_by_mentor.get(mt.id, []))
            ok_text = "符合" if mt.min_students <= assigned <= mt.max_students else ("未满保底" if assigned < mt.min_students else "超出上限")
            rows.append([
                i, mt.mentor_code, mt.name,
                dir_map[mt.direction_id].name if mt.direction_id in dir_map else "",
                mt.college, mt.title, mt.email or "",
                f"{mt.sub_group}组" if mt.sub_group else "—",
                mt.min_students, mt.max_students, float(mt.weight),
                mt.allocated_tickets, assigned, ok_text,
            ])
        _style_sheet(ws, f"{activity.name} — 导师工作量统计表", f"导出时间：{now_str}  |  参与导师：{sum(1 for m in mentors if m.is_participating)} 人", headers, rows, center_cols={1, 2, 4, 6, 8, 9, 10, 11, 12, 13, 14})
        return "导师工作量统计表.xlsx", _wb_to_bytes(wb)

    if report_type == "incomplete-students":
        ws = wb.active
        ws.title = "未完成抽签学生名单"
        headers = ["序号", "学号", "姓名", "专业", "班级", "应抽次数", "已抽次数", "剩余次数", "待抽方向"]
        rows = []
        idx = 1
        for s in students:
            st_tasks = tasks_by_student.get(s.id, [])
            req = sum(t.required_count for t in st_tasks)
            comp = sum(t.completed_count for t in st_tasks)
            if comp >= req:
                continue
            pending_dirs = [
                f"{dir_map[t.direction_id].name}(剩{t.required_count - t.completed_count})"
                for t in st_tasks if t.completed_count < t.required_count and t.direction_id in dir_map
            ]
            rows.append([idx, s.student_no, s.name, major_map[s.major_id].name if s.major_id in major_map else "", s.class_name, req, comp, req - comp, "、".join(pending_dirs)])
            idx += 1
        _style_sheet(ws, f"{activity.name} — 未完成抽签学生名单", f"导出时间：{now_str}  |  未完成人数：{len(rows)} 人", headers, rows, center_cols={1, 2, 4, 5, 6, 7, 8})
        return "未完成抽签学生名单.xlsx", _wb_to_bytes(wb)

    if report_type == "draw-records":
        ws = wb.active
        ws.title = "抽签记录明细"
        headers = ["序号", "抽签时间", "学号", "学生姓名", "专业", "方向", "第几次", "导师编号", "导师姓名", "导师学院", "职称", "专业分组", "来源", "备注/备案事由", "请求编号"]
        rows = []
        for i, rec in enumerate(records, start=1):
            st = student_map.get(rec.student_id)
            mt = mentor_map.get(rec.mentor_id)
            rows.append([
                i,
                _fmt_cn_time(rec.created_at),
                st.student_no if st else "",
                st.name if st else "",
                major_map[rec.major_id].name if rec.major_id in major_map else "",
                dir_map[rec.direction_id].name if rec.direction_id in dir_map else "",
                rec.draw_seq,
                mt.mentor_code if mt else "",
                mt.name if mt else "",
                mt.college if mt else "",
                mt.title if mt else "",
                f"{mt.sub_group}组" if (mt and mt.sub_group) else "—",
                _source_label(rec.source.value),
                rec.remark or "",
                rec.request_id,
            ])
        _style_sheet(ws, f"{activity.name} — 抽签记录明细表", f"导出时间：{now_str}  |  总记录数：{len(rows)} 条", headers, rows, center_cols={1, 2, 3, 5, 6, 7, 8, 11, 12, 13})
        return "抽签记录明细表.xlsx", _wb_to_bytes(wb)

    raise ValueError(f"不支持的报表类型: {report_type}")


def build_mentor_contacts_template_bytes(db: Session | None = None, activity: Activity | None = None) -> bytes:
    """生成导师邮箱/联系方式与查询码导入模板；若指定活动则自动预填现有导师名单（含编号精准防重名）。"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "导师联系信息"
    headers = ["导师编号", "导师方向", "所属学院", "姓名", "职称", "电子邮箱", "联系电话", "办公地点/备注", "自定义查询码(选填)"]
    rows: list[list[Any]] = []
    if db is not None and activity is not None:
        dirs = {d.id: d for d in db.scalars(select(Direction).where(Direction.activity_id == activity.id)).all()}
        mentors = db.scalars(
            select(Mentor).where(Mentor.activity_id == activity.id).order_by(Mentor.direction_id, Mentor.mentor_code)
        ).all()
        for m in mentors:
            rows.append([
                m.mentor_code,
                dirs[m.direction_id].name if m.direction_id in dirs else "",
                m.college,
                m.name,
                m.title,
                m.email or "",
                m.phone or "",
                m.office or "",
                "",
            ])
        title = f"{activity.name} — 导师邮箱与联系方式维护表"
        subtitle = "填写「电子邮箱」「联系电话」「办公地点/备注」后导回系统即可同步给学生与导师端（不改变任何签池或分配结果）。查询码留空则保持原查询码不变。"
    else:
        rows = [["SW-001", "水文", "水文院", "示例导师", "教授", "teacher@hhu.edu.cn", "13800000000", "闻天馆 301", ""]]
        title = "导师邮箱与联系方式导入模板"
        subtitle = "优先按「导师编号」精确匹配；若无编号，则按「姓名+学院」或「姓名+方向」匹配（跨院同名导师请务必填写编号或学院）。"
    _style_sheet(ws, title, subtitle, headers, rows, landscape=True, center_cols={1, 2, 3, 5, 9})
    return _wb_to_bytes(wb)


def _college_matches(a: str, b: str) -> bool:
    a, b = (a or "").strip(), (b or "").strip()
    if not a or not b:
        return False
    return a == b or a in b or b in a


def import_mentor_contacts_excel(
    db: Session,
    *,
    activity_id: int,
    file_bytes: bytes,
    use_phone_last4: bool = False,
) -> dict[str, Any]:
    """安全导入导师邮箱、电话、办公地点及可选查询码（支持多工作表原始 Excel 与标准模板，绝不修改名额、分组或抽签结果）。"""
    dir_list = list(db.scalars(select(Direction).where(Direction.activity_id == activity_id).order_by(Direction.sort_order, Direction.id)).all())
    dirs = {d.id: d for d in dir_list}
    mentors = db.scalars(select(Mentor).where(Mentor.activity_id == activity_id)).all()
    by_code = {m.mentor_code.strip().lower(): m for m in mentors}
    by_name: dict[str, list[Mentor]] = {}
    for m in mentors:
        by_name.setdefault(m.name.strip(), []).append(m)

    # 读取所有候选工作表（同时兼容标准多工作表 .xlsx 与 HTML .xls）
    sheets_data: list[tuple[str, list[tuple[Any, ...]]]] = []
    if file_bytes.lstrip().startswith(b"<"):
        sheets_data.append(("", _read_tabular_rows(file_bytes)))
    else:
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
        for sname in wb.sheetnames:
            ws = wb[sname]
            srows = list(ws.iter_rows(values_only=True))
            if srows:
                sheets_data.append((sname, srows))
        wb.close()

    if not sheets_data:
        raise ValueError("表格为空")

    updated = 0
    skipped = 0
    skipped_sheets: list[str] = []
    errors: list[str] = []
    preview_rows: list[dict[str, Any]] = []
    matched_any_header = False

    def _find_contact_header(rows: list[tuple[Any, ...]], allow_name_only: bool) -> tuple[int, dict[str, int]]:
        for i, r in enumerate(rows[:6]):
            vals = [_cell_str(x) for x in r]
            if any("姓名" in v or "编号" in v for v in vals) and any(
                k in v.lower() for v in vals for k in ("邮箱", "邮件", "mail", "电话", "手机", "联系方式", "办公", "查询码", "工号")
            ):
                return i, {h: idx for idx, h in enumerate(vals)}
        if allow_name_only:
            for i, r in enumerate(rows[:6]):
                vals = [_cell_str(x) for x in r]
                if any("姓名" in v for v in vals):
                    return i, {h: idx for idx, h in enumerate(vals)}
        return -1, {}

    is_single_sheet = len(sheets_data) == 1
    for sheet_name, rows in sheets_data:
        header_idx, headers = _find_contact_header(rows, allow_name_only=is_single_sheet)
        if not headers:
            if sheet_name:
                skipped_sheets.append(sheet_name)
            continue

        def col(*keys: str) -> int | None:
            for h, idx in headers.items():
                hl = h.lower()
                if any(k.lower() in hl for k in keys):
                    return idx
            return None

        c_code = col("唯一编号", "导师编号", "编号")
        c_name = col("姓名")
        c_college = col("学院")
        c_dir = col("方向")
        c_email = col("邮箱", "邮件", "email", "e-mail")
        c_phone = col("手机", "电话", "联系方式")
        c_office = col("办公", "备注", "地点", "微信")
        c_access = col("查询码", "登录码", "验证码", "工号")

        if c_code is None and c_name is None:
            if is_single_sheet:
                raise ValueError("未识别到「导师编号」或「姓名」列")
            if sheet_name:
                skipped_sheets.append(sheet_name)
            continue

        matched_any_header = True
        sheet_dir = _match_direction_by_sheet(sheet_name, dir_list) if sheet_name else None
        sheet_tag = f"「{sheet_name}」" if sheet_name and not is_single_sheet else ""

        for row_num, r in enumerate(rows[header_idx + 1 :], start=header_idx + 2):
            code = _cell_str(r[c_code]) if c_code is not None and c_code < len(r) else ""
            name = _cell_str(r[c_name]) if c_name is not None and c_name < len(r) else ""
            college = _cell_str(r[c_college]) if c_college is not None and c_college < len(r) else ""
            dir_txt = _cell_str(r[c_dir]) if c_dir is not None and c_dir < len(r) else ""
            email = _normalize_email_str(_cell_str(r[c_email])) if c_email is not None and c_email < len(r) else ""
            phone = _cell_str(r[c_phone]) if c_phone is not None and c_phone < len(r) else ""
            office = _cell_str(r[c_office]) if c_office is not None and c_office < len(r) else ""
            access = _cell_str(r[c_access]).upper() if c_access is not None and c_access < len(r) else ""

            if not code and not name:
                continue
            if not email and not phone and not office and not access:
                skipped += 1
                continue
            if email and not _is_valid_email_list(email):
                errors.append(f"{sheet_tag}第{row_num}行邮箱格式不正确：{email}")
                continue

            target: Mentor | None = None
            if code and code.lower() in by_code:
                target = by_code[code.lower()]
            elif name:
                cands = by_name.get(name, [])
                if len(cands) > 1 and sheet_dir is not None:
                    dir_cands = [m for m in cands if m.direction_id == sheet_dir.id]
                    if dir_cands:
                        cands = dir_cands
                if len(cands) > 1 and college:
                    col_cands = [m for m in cands if _college_matches(m.college, college)]
                    if col_cands:
                        cands = col_cands
                if len(cands) > 1 and dir_txt:
                    dt_cands = [
                        m for m in cands
                        if m.direction_id in dirs and (dir_txt in dirs[m.direction_id].name or dirs[m.direction_id].name in dir_txt)
                    ]
                    if dt_cands:
                        cands = dt_cands
                if len(cands) == 1:
                    target = cands[0]
                elif len(cands) > 1:
                    errors.append(f"{sheet_tag}第{row_num}行存在同名导师「{name}」，请补充导师编号或所属学院后重试")
                    continue

            if not target:
                errors.append(f"{sheet_tag}第{row_num}行未匹配到导师：{code or name}")
                continue

            if email:
                target.email = email
            if phone:
                target.phone = phone
            if office:
                target.office = office

            new_code = access
            if not new_code and use_phone_last4 and phone:
                digits = re.sub(r"\D+", "", phone)
                if len(digits) >= 4:
                    new_code = digits[-4:]
            if new_code:
                if len(new_code) < 4 or len(new_code) > 32:
                    errors.append(f"{sheet_tag}第{row_num}行查询码长度需为 4～32 位：{new_code}")
                    continue
                target.access_code_hash = hash_access_code(new_code)
                target.access_code_cipher = encrypt_access_code(new_code)

            updated += 1
            if len(preview_rows) < 20:
                preview_rows.append({
                    "mentor_code": target.mentor_code,
                    "name": target.name,
                    "college": target.college,
                    "direction_name": dirs[target.direction_id].name if target.direction_id in dirs else "",
                    "email": target.email,
                    "phone": target.phone,
                    "office": target.office,
                    "code_updated": bool(new_code),
                })

    if not matched_any_header:
        raise ValueError("未识别到包含「姓名/导师编号」与「邮箱/电话」列的导师工作表")

    db.flush()
    return {
        "updated": updated,
        "skipped": skipped,
        "skipped_sheets": skipped_sheets,
        "errors": errors,
        "preview_rows": preview_rows,
    }


def export_mentor_codes_excel(db: Session, activity: Activity, login_url: str = "") -> bytes:
    """导出公文级导师登录查询码与联系方式分发单。"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "导师查询码分发单"
    dirs = {d.id: d for d in db.scalars(select(Direction).where(Direction.activity_id == activity.id)).all()}
    mentors = db.scalars(
        select(Mentor)
        .where(Mentor.activity_id == activity.id, Mentor.is_participating.is_(True))
        .order_by(Mentor.direction_id, Mentor.mentor_code)
    ).all()
    headers = ["序号", "导师编号", "姓名", "方向", "所属学院", "职称", "电子邮箱", "联系电话", "已分配学生数", "专属查询码", "登录地址"]
    rows = []
    for i, m in enumerate(mentors, start=1):
        plain_code = decrypt_access_code(m.access_code_cipher) if m.access_code_cipher else ""
        rows.append([
            i,
            m.mentor_code,
            m.name,
            dirs[m.direction_id].name if m.direction_id in dirs else "",
            m.college,
            m.title,
            m.email or "",
            m.phone or "",
            m.drawn_count,
            plain_code or "尚未生成",
            login_url,
        ])
    _style_sheet(
        ws,
        f"{activity.name} — 导师查询码与联系方式分发单",
        f"导出时间：{_fmt_cn_time()}  |  导师人数：{len(rows)}  |  请按导师本人私密分发查询码，导师可凭姓名（或编号）+查询码登录查看本人指导学生。",
        headers,
        rows,
        landscape=True,
        center_cols={1, 2, 4, 6, 9, 10},
    )
    return _wb_to_bytes(wb)
