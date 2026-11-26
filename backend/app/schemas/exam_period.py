"""ExamPeriod schemas."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.models.enums import Semester


class ExamPeriodCreate(BaseModel):
    class_id: int
    semester: Semester
    start_date: date
    end_date: date
    label: str = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def check_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date must not be before start_date")
        return self


class ExamPeriodUpdate(BaseModel):
    semester: Semester | None = None
    start_date: date | None = None
    end_date: date | None = None
    label: str | None = Field(default=None, min_length=1, max_length=100)


class ExamPeriodOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    class_id: int
    semester: Semester
    start_date: date
    end_date: date
    label: str
