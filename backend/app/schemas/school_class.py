"""Class schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ClassCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    level_id: int
    capacity: int = Field(default=30, ge=1)
    academic_year_id: int


class ClassUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    level_id: int | None = None
    capacity: int | None = Field(default=None, ge=1)
    academic_year_id: int | None = None


class ClassOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    level_id: int
    capacity: int
    academic_year_id: int


class ClassAssignStudents(BaseModel):
    level_id: int
    academic_year_id: int | None = None
    # If None -> assign ALL currently-unassigned students of the level.
    student_ids: list[int] | None = None
