"""YearResult — end-of-year promotion outcome for a student."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import DateTime, Enum, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import YearResultStatus


class YearResult(Base):
    __tablename__ = "year_results"
    __table_args__ = (
        UniqueConstraint("student_id", "academic_year_id", name="uq_year_result_student_year"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False, index=True)
    academic_year_id: Mapped[int] = mapped_column(ForeignKey("academic_years.id"), nullable=False, index=True)
    s1_average: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    s2_average: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    year_average: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    status: Mapped[YearResultStatus] = mapped_column(
        Enum(YearResultStatus, native_enum=False, length=20), nullable=False
    )
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
