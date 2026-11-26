"""Feedback schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class FeedbackCreate(BaseModel):
    student_id: int
    text: str = Field(min_length=1, max_length=4000)


class FeedbackOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    teacher_id: int
    student_id: int
    text: str
    created_at: datetime
