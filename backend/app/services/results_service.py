"""Load grades from the DB and compute per-student semester/year averages."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.academic_year import AcademicYear
from app.models.enums import Semester
from app.models.grade import Grade
from app.models.school_class import SchoolClass
from app.models.subject import Subject
from app.services.grades_service import semester_average, year_average


async def subject_coefficients(db: AsyncSession) -> dict[int, Decimal]:
    rows = await db.execute(select(Subject.id, Subject.coefficient))
    return {sid: (coef if coef is not None else Decimal("1")) for sid, coef in rows.all()}


async def student_year_grades(db: AsyncSession, student_id: int, academic_year_id: int) -> list[Grade]:
    """All grades for a student in classes belonging to the given academic year."""
    stmt = (
        select(Grade)
        .join(SchoolClass, Grade.class_id == SchoolClass.id)
        .where(Grade.student_id == student_id)
        .where(SchoolClass.academic_year_id == academic_year_id)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def student_semester_averages(
    db: AsyncSession, student_id: int, academic_year_id: int
) -> tuple[Decimal | None, Decimal | None]:
    """Return (s1_average, s2_average) for a student in an academic year."""
    grades = await student_year_grades(db, student_id, academic_year_id)
    coefs = await subject_coefficients(db)
    s1 = semester_average([g for g in grades if g.semester == Semester.S1], coefs)
    s2 = semester_average([g for g in grades if g.semester == Semester.S2], coefs)
    return s1, s2


async def student_year_average(
    db: AsyncSession, student_id: int, academic_year: AcademicYear
) -> tuple[Decimal | None, Decimal | None, Decimal | None]:
    """Return (s1, s2, year_average) using the year's configured weights."""
    s1, s2 = await student_semester_averages(db, student_id, academic_year.id)
    ya = year_average(s1, s2, academic_year.weight_s1, academic_year.weight_s2)
    return s1, s2, ya


async def current_academic_year(db: AsyncSession) -> AcademicYear | None:
    result = await db.execute(select(AcademicYear).where(AcademicYear.is_current.is_(True)))
    return result.scalars().first()
