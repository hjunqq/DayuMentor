from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class AdminLoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class StudentLoginRequest(BaseModel):
    student_no: str = Field(..., min_length=1, max_length=64)
    access_code: str = Field(..., min_length=4, max_length=32)
    activity_slug: str | None = Field(default=None, max_length=64)


class StudentDrawRequest(BaseModel):
    direction_id: int
    idempotency_key: str = Field(..., min_length=6, max_length=128)
    expected_seq: int | None = Field(default=None, ge=1, le=20)


class ActivityCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    academic_year: str = Field(default="2026-2027", max_length=32)
    description: str = ""
    rules_text: str = ""
    public_slug: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    is_demo: bool = False
    start_at: datetime | None = None
    end_at: datetime | None = None


class ActivityUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    academic_year: str | None = Field(default=None, max_length=32)
    description: str | None = None
    rules_text: str | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None


class DirectionCreateRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=32)
    name: str = Field(..., min_length=1, max_length=80)
    sheet_aliases: str = ""
    sort_order: int = 0
    is_enabled: bool = True
    enforce_group_mutex: bool = False


class DirectionUpdateRequest(BaseModel):
    name: str | None = None
    sheet_aliases: str | None = None
    sort_order: int | None = None
    is_enabled: bool | None = None
    enforce_group_mutex: bool | None = None


class MajorCreateRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=32)
    name: str = Field(..., min_length=1, max_length=80)
    full_name: str = ""
    sort_order: int = 0
    is_enabled: bool = True


class MajorUpdateRequest(BaseModel):
    name: str | None = None
    full_name: str | None = None
    sort_order: int | None = None
    is_enabled: bool | None = None


class MajorDirectionItem(BaseModel):
    direction_id: int
    default_draw_count: int = Field(..., ge=1, le=10)
    sort_order: int = 0


class MajorDirectionsConfigRequest(BaseModel):
    items: list[MajorDirectionItem]


class AssignExtraQuotaRequest(BaseModel):
    direction_id: int
    extra_count: int = Field(..., ge=0, le=500)
    extra_draw_per_student: int = Field(default=1, ge=1, le=10)
    mode: str = Field(default="RANDOM", pattern=r"^(RANDOM|MANUAL)$")
    manual_student_ids: list[int] | None = None


class LockExtraQuotaRequest(BaseModel):
    locked: bool = True


class StudentCreateRequest(BaseModel):
    major_id: int
    student_no: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=100)
    class_name: str = ""
    access_code: str | None = None
    phone: str | None = None
    email: str | None = None
    is_simulated: bool = False


class StudentUpdateRequest(BaseModel):
    major_id: int | None = None
    name: str | None = None
    class_name: str | None = None
    phone: str | None = None
    email: str | None = None
    is_active: bool | None = None


class StudentSelfContactUpdateRequest(BaseModel):
    phone: str = Field(default="", max_length=64)
    email: str = Field(default="", max_length=160)


class TaskOverrideRequest(BaseModel):
    required_count: int = Field(..., ge=0, le=10)


class GenerateCodesRequest(BaseModel):
    overwrite: bool = False
    student_ids: list[int] | None = None


class MentorCreateRequest(BaseModel):
    direction_id: int
    mentor_code: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=100)
    college: str = ""
    title: str = ""
    sub_group: str = ""
    min_students: int = Field(..., ge=0, le=100)
    max_students: int = Field(..., ge=0, le=100)
    weight: float = Field(default=1.0, gt=0, le=1000)
    email: str | None = None
    phone: str | None = None
    office: str | None = None
    access_code: str | None = None
    is_participating: bool = True
    is_simulated: bool = False


class MentorUpdateRequest(BaseModel):
    direction_id: int | None = None
    name: str | None = None
    college: str | None = None
    title: str | None = None
    sub_group: str | None = None
    min_students: int | None = Field(default=None, ge=0, le=100)
    max_students: int | None = Field(default=None, ge=0, le=100)
    weight: float | None = Field(default=None, gt=0, le=1000)
    email: str | None = None
    phone: str | None = None
    office: str | None = None
    access_code: str | None = None
    is_participating: bool | None = None


class MentorLoginRequest(BaseModel):
    identifier: str = Field(..., min_length=1, max_length=64)
    access_code: str = Field(..., min_length=4, max_length=32)
    college: str | None = Field(default=None, max_length=120)
    activity_slug: str | None = Field(default=None, max_length=64)


class MentorSelfContactUpdateRequest(BaseModel):
    email: str = Field(default="", max_length=160)
    phone: str = Field(default="", max_length=64)
    office: str = Field(default="", max_length=160)
    new_access_code: str | None = Field(default=None, max_length=32)


class AdminMentorContactUpdateRequest(BaseModel):
    email: str | None = Field(default=None, max_length=160)
    phone: str | None = Field(default=None, max_length=64)
    office: str | None = Field(default=None, max_length=160)
    access_code: str | None = Field(default=None, max_length=32)


class GenerateMentorCodesRequest(BaseModel):
    overwrite: bool = False
    mentor_ids: list[int] | None = None


class GeneratePoolsRequest(BaseModel):
    direction_id: int | None = None


class SimulationRunRequest(BaseModel):
    rounds: int = Field(default=1, ge=1, le=2000)


class PreAssignmentCreateRequest(BaseModel):
    student_id: int
    mentor_id: int
    remark: str = Field(default="", max_length=255)


class ApiMessage(BaseModel):
    message: str
    data: Any = None
