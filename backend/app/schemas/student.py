"""Student schemas."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field

from app.models.enums import UserStatus


class StudentOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    user_id: int
    student_code: str
    full_name: str
    age: int
    phone: str
    level_id: int | None
    current_class_id: int | None
    academic_year_id: int | None


class StudentDetail(StudentOut):
    email: str
    status: UserStatus
    level_name: str | None = None
    class_name: str | None = None
    academic_year_label: str | None = None


class StudentCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=255)
    age: int = Field(ge=5, le=100)
    phone: str = Field(min_length=1, max_length=50)
    email: EmailStr
    password: str | None = Field(default=None, min_length=8, max_length=128)
    level_id: int | None = None
    current_class_id: int | None = None
    academic_year_id: int | None = None
    status: UserStatus = UserStatus.active


class StudentUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    age: int | None = Field(default=None, ge=5, le=100)
    phone: str | None = Field(default=None, min_length=1, max_length=50)
    email: EmailStr | None = None
    level_id: int | None = None
    current_class_id: int | None = None
    academic_year_id: int | None = None
    status: UserStatus | None = None


class StudentClassAssignment(BaseModel):
    current_class_id: int | None = None


class StudentListFilters(BaseModel):
    search: str | None = None
    level_id: int | None = None
    class_id: int | None = None
    status: UserStatus | None = None
    academic_year_id: int | None = None
