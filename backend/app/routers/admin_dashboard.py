"""Admin dashboard router — summary counts."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
from app.models.academic_year import AcademicYear
from app.models.enums import UserStatus
from app.models.school_class import SchoolClass
from app.models.student import Student
from app.models.teacher import Teacher
from app.models.user import User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/dashboard", response_model=dict)
async def dashboard(db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    async def count_students() -> int:
        return (
            await db.execute(
                select(func.count()).select_from(Student).join(User, Student.user_id == User.id).where(User.status == UserStatus.active)
            )
        ).scalar_one()

    students = await count_students()
    teachers = (await db.execute(select(func.count()).select_from(Teacher))).scalar_one()
    classes = (await db.execute(select(func.count()).select_from(SchoolClass))).scalar_one()
    pending = (
        await db.execute(
            select(func.count()).select_from(Student).join(User, Student.user_id == User.id).where(User.status == UserStatus.pending)
        )
    ).scalar_one()
    current_year = (await db.execute(select(AcademicYear).where(AcademicYear.is_current.is_(True)))).scalars().first()

    return {
        "students": students,
        "teachers": teachers,
        "classes": classes,
        "pending_registrations": pending,
        "current_academic_year": (
            {"id": current_year.id, "label": current_year.label} if current_year else None
        ),
    }

