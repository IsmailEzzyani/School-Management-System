"""Enrollment schemas."""

from __future__ import annotations

from pydantic import BaseModel

from app.models.enums import EnrollmentResult


class EnrollmentOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    student_id: int
    class_id: int
    academic_year_id: int
    result: EnrollmentResult
