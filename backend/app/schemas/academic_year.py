"""AcademicYear schemas."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.services.grades_service import validate_weights_sum_to_one


class AcademicYearCreate(BaseModel):
    label: str = Field(min_length=1, max_length=50)
    start_date: date
    end_date: date
    is_current: bool = False
    weight_s1: Decimal = Decimal("0.4")
    weight_s2: Decimal = Decimal("0.6")
    passing_mark: Decimal = Field(default=Decimal("10.0"), ge=0, le=20)

    @model_validator(mode="after")
    def check_weights(self):
        validate_weights_sum_to_one(self.weight_s1, self.weight_s2)
        if self.end_date < self.start_date:
            raise ValueError("end_date must not be before start_date")
        return self


class AcademicYearUpdate(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=50)
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None
    weight_s1: Decimal | None = None
    weight_s2: Decimal | None = None
    passing_mark: Decimal | None = Field(default=None, ge=0, le=20)

    @model_validator(mode="after")
    def check_weights_if_both(self):
        if self.weight_s1 is not None and self.weight_s2 is not None:
            validate_weights_sum_to_one(self.weight_s1, self.weight_s2)
        return self


class AcademicYearOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    label: str
    start_date: date
    end_date: date
    is_current: bool
    weight_s1: Decimal
    weight_s2: Decimal
    passing_mark: Decimal
