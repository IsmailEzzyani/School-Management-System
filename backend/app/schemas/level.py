"""Level schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LevelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class LevelUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)


class LevelOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
