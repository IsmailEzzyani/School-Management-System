"""Program schemas."""

from __future__ import annotations

from pydantic import BaseModel

from app.models.enums import Semester


class ProgramCreate(BaseModel):
    class_id: int
    semester: Semester
    subject_id: int
    description: str | None = None


class ProgramUpdate(BaseModel):
    semester: Semester | None = None
    subject_id: int | None = None
    description: str | None = None


class ProgramOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    class_id: int
    semester: Semester
    subject_id: int
    description: str | None
