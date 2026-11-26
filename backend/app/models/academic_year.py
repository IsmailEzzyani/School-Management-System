"""AcademicYear model — per-year weights and passing mark."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import Boolean, Date, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

# Defaults mandated by the spec.
DEFAULT_WEIGHT_S1 = Decimal("0.4")
DEFAULT_WEIGHT_S2 = Decimal("0.6")
DEFAULT_PASSING_MARK = Decimal("10.0")


class AcademicYear(Base):
    __tablename__ = "academic_years"

    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)  # e.g. "2025-2026"
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Promotion configuration — weights must sum to 1 (validated in service + schema).
    weight_s1: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=DEFAULT_WEIGHT_S1)
    weight_s2: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=DEFAULT_WEIGHT_S2)
    passing_mark: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=DEFAULT_PASSING_MARK)
