"""Promotion schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import YearResultStatus


class PromotionPreviewItem(BaseModel):
    student_id: int
    student_code: str
    full_name: str
    class_id: int | None
    class_name: str | None
    level_id: int | None
    level_name: str | None
    s1_average: Decimal | None
    s2_average: Decimal | None
    year_average: Decimal | None
    incomplete: bool
    projected_result: str
    target_level_id: int | None = None
    target_level_name: str | None = None


class PromotionPreview(BaseModel):
    academic_year_id: int
    academic_year_label: str
    passing_mark: Decimal
    weight_s1: Decimal
    weight_s2: Decimal
    already_applied: bool
    items: list[PromotionPreviewItem]


class PromotionOverride(BaseModel):
    student_id: int
    result: str = Field(pattern="^(passed|failed)$")


class PromotionApplyRequest(BaseModel):
    academic_year_id: int
    target_academic_year_id: int | None = None
    overrides: list[PromotionOverride] = []
    # Include 'incomplete' students (excluded by default unless overridden).
    include_incomplete: bool = False


class PromotionApplyResponse(BaseModel):
    source_academic_year_id: int
    target_academic_year_id: int
    promoted: int
    repeated: int
    skipped_incomplete: int
    assignments: dict[int, int | None]


class YearResultOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    student_id: int
    academic_year_id: int
    s1_average: Decimal | None
    s2_average: Decimal | None
    year_average: Decimal
    status: YearResultStatus
    decided_at: datetime
