"""Teacher schemas."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field

from app.models.enums import UserStatus


class TeacherOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    user_id: int
    teacher_code: str
    full_name: str
    phone: str | None


class TeacherDetail(TeacherOut):
    email: str
    status: UserStatus


class TeacherCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=50)
    # optional explicit temp password; otherwise generated
    temp_password: str | None = Field(default=None, min_length=8, max_length=128)


class TeacherCreateResponse(TeacherDetail):
    # Returned once so admin can hand credentials to the teacher.
    temp_password: str


class TeacherUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)
    status: UserStatus | None = None


class TeacherAssignmentCreate(BaseModel):
    teacher_id: int
    class_id: int
    subject_id: int


class TeacherAssignmentOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    teacher_id: int
    class_id: int
    subject_id: int
