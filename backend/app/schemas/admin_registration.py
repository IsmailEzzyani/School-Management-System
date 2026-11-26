"""Admin registration (pending approval) schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.student import StudentDetail


class PendingRegistration(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    student_code: str
    full_name: str
    age: int
    phone: str
    email: str
    created_at: str | None = None


class ApproveRegistration(BaseModel):
    # Admin-only level assignment — required on approval. Never age-based.
    level_id: int
    academic_year_id: int | None = None  # default: current year
    current_class_id: int | None = None


class RejectRegistration(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class ApprovalResult(BaseModel):
    student: StudentDetail
    message: str
