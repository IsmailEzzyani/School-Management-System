"""Grade schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.models.enums import Semester


class GradeCreate(BaseModel):
    student_id: int
    subject_id: int
    class_id: int
    semester: Semester
    score: Decimal = Field(ge=0, le=20)
    comment: str | None = None


class GradeUpdate(BaseModel):
    score: Decimal | None = Field(default=None, ge=0, le=20)
    comment: str | None = None
    semester: Semester | None = None
    subject_id: int | None = None

    @field_validator("score")
    @classmethod
    def score_range(cls, v):
        if v is not None and not (0 <= v <= 20):
            raise ValueError("score must be between 0 and 20")
        return v


class GradeOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    student_id: int
    subject_id: int
    class_id: int
    teacher_id: int
    semester: Semester
    score: Decimal
    comment: str | None
    created_at: datetime
