from datetime import datetime
from decimal import Decimal
import enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utcnow


class ActivityStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    READY = "READY"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    ENDED = "ENDED"
    ARCHIVED = "ARCHIVED"


class ExtraQuotaMode(str, enum.Enum):
    RANDOM = "RANDOM"
    MANUAL = "MANUAL"


class TaskOverrideType(str, enum.Enum):
    DEFAULT = "DEFAULT"
    RANDOM_EXTRA = "RANDOM_EXTRA"
    ADMIN_MANUAL = "ADMIN_MANUAL"


class TicketType(str, enum.Enum):
    BASE = "BASE"
    EXTRA = "EXTRA"
    PRE_ASSIGNED = "PRE_ASSIGNED"


class TicketStatus(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    DRAWN = "DRAWN"


class DrawSource(str, enum.Enum):
    STUDENT_ONLINE = "STUDENT_ONLINE"
    ADMIN_MAKEUP = "ADMIN_MAKEUP"
    PRE_ASSIGNED = "PRE_ASSIGNED"


class SimulationMode(str, enum.Enum):
    SINGLE = "SINGLE"
    BATCH = "BATCH"


class Admin(Base):
    __tablename__ = "admins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="admin", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    academic_year: Mapped[str] = mapped_column(String(32), default="2026-2027", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    rules_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[ActivityStatus] = mapped_column(
        Enum(ActivityStatus, name="activity_status", native_enum=False),
        default=ActivityStatus.DRAFT,
        nullable=False,
        index=True,
    )
    public_slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    start_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    pool_commitment_hash: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    majors: Mapped[list["Major"]] = relationship(back_populates="activity", cascade="all, delete-orphan")
    directions: Mapped[list["Direction"]] = relationship(back_populates="activity", cascade="all, delete-orphan")


class Direction(Base):
    __tablename__ = "directions"
    __table_args__ = (
        UniqueConstraint("activity_id", "code", name="uq_direction_activity_code"),
        CheckConstraint("remaining_tickets_count >= 0", name="ck_direction_remaining_non_neg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    sheet_aliases: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    enforce_group_mutex: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    pool_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    total_required_tickets: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    min_capacity_sum: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_capacity_sum: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    base_tickets_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extra_tickets_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pre_assigned_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    drawn_tickets_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    remaining_tickets_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pool_commitment_hash: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    pool_generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    activity: Mapped["Activity"] = relationship(back_populates="directions")


class Major(Base):
    __tablename__ = "majors"
    __table_args__ = (
        UniqueConstraint("activity_id", "code", name="uq_major_activity_code"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # 支持如土木工程 15 名学生中 2 名多抽 1 次（人数、每人增加次数、产生方式均配置化）
    extra_quota_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extra_draw_per_student: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    extra_quota_direction_id: Mapped[int | None] = mapped_column(ForeignKey("directions.id", ondelete="SET NULL"), nullable=True)
    extra_quota_mode: Mapped[ExtraQuotaMode] = mapped_column(
        Enum(ExtraQuotaMode, name="extra_quota_mode", native_enum=False),
        default=ExtraQuotaMode.RANDOM,
        nullable=False,
    )
    extra_quota_locked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    activity: Mapped["Activity"] = relationship(back_populates="majors")
    direction_configs: Mapped[list["MajorDirection"]] = relationship(back_populates="major", cascade="all, delete-orphan")


class MajorDirection(Base):
    __tablename__ = "major_directions"
    __table_args__ = (
        UniqueConstraint("major_id", "direction_id", name="uq_major_direction"),
        CheckConstraint("default_draw_count >= 1", name="ck_md_default_count_pos"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    major_id: Mapped[int] = mapped_column(ForeignKey("majors.id", ondelete="CASCADE"), nullable=False)
    direction_id: Mapped[int] = mapped_column(ForeignKey("directions.id", ondelete="CASCADE"), nullable=False)
    default_draw_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    major: Mapped["Major"] = relationship(back_populates="direction_configs")
    direction: Mapped["Direction"] = relationship()


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        UniqueConstraint("activity_id", "student_no", name="uq_student_activity_no"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    major_id: Mapped[int] = mapped_column(ForeignKey("majors.id", ondelete="RESTRICT"), nullable=False, index=True)
    student_no: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    class_name: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    access_code_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    access_code_cipher: Mapped[str] = mapped_column(Text, default="", nullable=False)
    phone: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    email: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    sso_uid: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    failed_login_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_all_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    major: Mapped["Major"] = relationship()
    tasks: Mapped[list["StudentDirectionTask"]] = relationship(back_populates="student", cascade="all, delete-orphan")


class StudentDirectionTask(Base):
    __tablename__ = "student_direction_tasks"
    __table_args__ = (
        UniqueConstraint("student_id", "direction_id", name="uq_student_direction_task"),
        CheckConstraint("required_count >= 0", name="ck_task_required_non_neg"),
        CheckConstraint("completed_count >= 0", name="ck_task_completed_non_neg"),
        CheckConstraint("completed_count <= required_count", name="ck_task_completed_le_required"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    direction_id: Mapped[int] = mapped_column(ForeignKey("directions.id", ondelete="CASCADE"), nullable=False, index=True)
    required_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    override_type: Mapped[TaskOverrideType] = mapped_column(
        Enum(TaskOverrideType, name="task_override_type", native_enum=False),
        default=TaskOverrideType.DEFAULT,
        nullable=False,
    )
    completed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    student: Mapped["Student"] = relationship(back_populates="tasks")
    direction: Mapped["Direction"] = relationship()


class Mentor(Base):
    __tablename__ = "mentors"
    __table_args__ = (
        UniqueConstraint("activity_id", "mentor_code", name="uq_mentor_activity_code"),
        CheckConstraint("min_students >= 0", name="ck_mentor_min_non_neg"),
        CheckConstraint("max_students >= min_students", name="ck_mentor_max_ge_min"),
        CheckConstraint("weight > 0", name="ck_mentor_weight_pos"),
        CheckConstraint("drawn_count >= 0", name="ck_mentor_drawn_non_neg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    direction_id: Mapped[int] = mapped_column(ForeignKey("directions.id", ondelete="RESTRICT"), nullable=False, index=True)
    mentor_code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    college: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    title: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    sub_group: Mapped[str] = mapped_column(String(32), default="", nullable=False)
    min_students: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    max_students: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    weight: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=Decimal("1.0000"), nullable=False)
    is_participating: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allocated_tickets: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    drawn_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    email: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    phone: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    office: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    access_code_hash: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    access_code_cipher: Mapped[str] = mapped_column(Text, default="", nullable=False)
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    direction: Mapped["Direction"] = relationship()


class PoolTicket(Base):
    __tablename__ = "pool_tickets"
    __table_args__ = (
        UniqueConstraint("activity_id", "ticket_code", name="uq_ticket_activity_code"),
        Index("ix_pool_ticket_lookup", "activity_id", "direction_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False)
    direction_id: Mapped[int] = mapped_column(ForeignKey("directions.id", ondelete="CASCADE"), nullable=False)
    mentor_id: Mapped[int] = mapped_column(ForeignKey("mentors.id", ondelete="CASCADE"), nullable=False, index=True)
    ticket_code: Mapped[str] = mapped_column(String(64), nullable=False)
    ticket_type: Mapped[TicketType] = mapped_column(
        Enum(TicketType, name="ticket_type", native_enum=False, length=32),
        nullable=False,
    )
    status: Mapped[TicketStatus] = mapped_column(
        Enum(TicketStatus, name="ticket_status", native_enum=False),
        default=TicketStatus.AVAILABLE,
        nullable=False,
    )
    drawn_by_student_id: Mapped[int | None] = mapped_column(ForeignKey("students.id", ondelete="SET NULL"), nullable=True)
    drawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    mentor: Mapped["Mentor"] = relationship()


class DrawRecord(Base):
    __tablename__ = "draw_records"
    __table_args__ = (
        UniqueConstraint("ticket_id", name="uq_draw_ticket"),
        UniqueConstraint("activity_id", "student_id", "direction_id", "draw_seq", name="uq_draw_student_dir_seq"),
        UniqueConstraint("activity_id", "student_id", "mentor_id", name="uq_draw_student_mentor"),
        UniqueConstraint("activity_id", "student_id", "idempotency_key", name="uq_draw_student_idempotency"),
        Index("ix_draw_activity_direction", "activity_id", "direction_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="RESTRICT"), nullable=False, index=True)
    major_id: Mapped[int] = mapped_column(ForeignKey("majors.id", ondelete="RESTRICT"), nullable=False)
    direction_id: Mapped[int] = mapped_column(ForeignKey("directions.id", ondelete="RESTRICT"), nullable=False)
    mentor_id: Mapped[int] = mapped_column(ForeignKey("mentors.id", ondelete="RESTRICT"), nullable=False, index=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("pool_tickets.id", ondelete="RESTRICT"), nullable=False)
    draw_seq: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[DrawSource] = mapped_column(
        Enum(DrawSource, name="draw_source", native_enum=False, length=32),
        default=DrawSource.STUDENT_ONLINE,
        nullable=False,
    )
    remark: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    request_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    client_ip: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    user_agent: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    student: Mapped["Student"] = relationship()
    major: Mapped["Major"] = relationship()
    direction: Mapped["Direction"] = relationship()
    mentor: Mapped["Mentor"] = relationship()


class SimulationRun(Base):
    __tablename__ = "simulation_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    admin_id: Mapped[int | None] = mapped_column(ForeignKey("admins.id", ondelete="SET NULL"), nullable=True)
    mode: Mapped[SimulationMode] = mapped_column(
        Enum(SimulationMode, name="simulation_mode", native_enum=False),
        nullable=False,
    )
    rounds: Mapped[int] = mapped_column(Integer, nullable=False)
    all_passed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    summary_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    sample_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_activity_created", "activity_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    activity_id: Mapped[int | None] = mapped_column(ForeignKey("activities.id", ondelete="SET NULL"), nullable=True)
    actor_type: Mapped[str] = mapped_column(String(32), nullable=False)  # ADMIN / STUDENT / SYSTEM
    actor_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actor_name: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    target_id: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    request_id: Mapped[str] = mapped_column(String(64), default="", nullable=False, index=True)
    ip_address: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    detail_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PreAssignment(Base):
    """发布前先行定向备案表：锁定师生绑定关系，并在签池生成时自动扣减双方名额、公开来源。"""
    __tablename__ = "pre_assignments"
    __table_args__ = (
        UniqueConstraint("activity_id", "student_id", "mentor_id", name="uq_pre_assign_student_mentor"),
        Index("ix_pre_assign_act_dir", "activity_id", "direction_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    direction_id: Mapped[int] = mapped_column(ForeignKey("directions.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    mentor_id: Mapped[int] = mapped_column(ForeignKey("mentors.id", ondelete="CASCADE"), nullable=False, index=True)
    remark: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("admins.id", ondelete="SET NULL"), nullable=True)
    created_by_name: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    student: Mapped["Student"] = relationship()
    mentor: Mapped["Mentor"] = relationship()
    direction: Mapped["Direction"] = relationship()


class AuthAttempt(Base):
    __tablename__ = "auth_attempts"
    __table_args__ = (
        Index("ix_auth_attempt_ip_scope_time", "ip_address", "scope", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ip_address: Mapped[str] = mapped_column(String(64), nullable=False)
    scope: Mapped[str] = mapped_column(String(32), nullable=False)  # admin / student
    identifier: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    success: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
