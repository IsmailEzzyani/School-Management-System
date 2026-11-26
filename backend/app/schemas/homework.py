"""Homework schemas."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class HomeworkCreate(BaseModel):
    class_id: int
    subject_id: int
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    due_date: date


class HomeworkUpdate(BaseModel):
    subject_id: int | None = None
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    due_date: date | None = None


class HomeworkOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    teacher_id: int
    class_id: int
    subject_id: int
    title: str
    description: str | None
    due_date: date
