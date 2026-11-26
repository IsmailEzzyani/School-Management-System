"""Subject schemas."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field


class SubjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    coefficient: Decimal = Field(default=Decimal("1"), ge=0)


class SubjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    coefficient: Decimal | None = Field(default=None, ge=0)


class SubjectOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    coefficient: Decimal
