"""Level model — e.g. 'Year 1' ... 'Year 12'.

Ordering by `id` defines which level is "higher": a passed student moves to
the lowest-id level greater than their current one. No age-based placement.
"""

from __future__ import annotations

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Level(Base):
    __tablename__ = "levels"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
