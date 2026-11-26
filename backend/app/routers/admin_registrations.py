"""Admin registrations router — pending approvals + level assignment."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
from app.core.errors import NOT_FOUND, VALIDATION_ERROR, AppError
from app.models.enums import NotificationType, UserRole, UserStatus
from app.models.level import Level
from app.models.student import Student
from app.models.user import User
from app.schemas.admin_registration import (
    ApprovalResult,
    ApproveRegistration,
    PendingRegistration,
    RejectRegistration,
)
from app.schemas.student import StudentDetail
from app.services.notification_service import create_notification
from app.services.results_service import current_academic_year

router = APIRouter(prefix="/admin/registrations", tags=["admin"])


@router.get("", response_model=list[PendingRegistration])
async def list_pending(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
    search: str | None = Query(None),
) -> list[PendingRegistration]:
    stmt = (
        select(Student, User)
        .join(User, Student.user_id == User.id)
        .where(User.role == UserRole.student)
        .where(User.status == UserStatus.pending)
    )
    if search:
        like = f"%{search.lower()}%"
        stmt = stmt.where(func.lower(Student.full_name).like(like) | func.lower(User.email).like(like) | func.lower(Student.student_code).like(like))
    stmt = stmt.order_by(Student.full_name.asc())
    rows = (await db.execute(stmt)).all()
    return [
        PendingRegistration(
            id=s.id,
            student_code=s.student_code,
            full_name=s.full_name,
            age=s.age,
            phone=s.phone,
            email=u.email,
            created_at=u.created_at.isoformat() if u.created_at else None,
        )
        for (s, u) in rows
    ]


@router.get("/count", response_model=dict)
async def pending_count(db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    count = (
        await db.execute(
            select(func.count()).select_from(Student).join(User, Student.user_id == User.id).where(User.status == UserStatus.pending)
        )
    ).scalar_one()
    return {"pending": count}


@router.post("/{student_id}/approve", response_model=ApprovalResult)
async def approve_registration(
    student_id: int,
    payload: ApproveRegistration,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> ApprovalResult:
    student = await db.get(Student, student_id)
    if student is None:
        raise AppError(404, "Student not found", NOT_FOUND)
    user = await db.get(User, student.user_id)
    if user is None:
        raise AppError(404, "User not found", NOT_FOUND)

    level = await db.get(Level, payload.level_id)
    if level is None:
        raise AppError(404, "Level not found", NOT_FOUND)

    # academic year: explicit or current
    year_id = payload.academic_year_id
    if year_id is None:
        year = await current_academic_year(db)
        if year is None:
            raise AppError(400, "No current academic year. Create/set one first.", VALIDATION_ERROR)
        year_id = year.id

    student.level_id = payload.level_id  # Admin-only placement; never age-based
    student.academic_year_id = year_id
    if payload.current_class_id is not None:
        student.current_class_id = payload.current_class_id
    user.status = UserStatus.active

    await create_notification(
        db,
        student_id=student.id,
        type=NotificationType.approval,
        message="Your registration has been approved. Welcome!",
        related_id=student.id,
    )
    await db.commit()
    await db.refresh(student)

    return ApprovalResult(student=await _detail(db, student), message="Registration approved.")


@router.post("/{student_id}/reject", response_model=ApprovalResult)
async def reject_registration(
    student_id: int,
    payload: RejectRegistration,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> ApprovalResult:
    student = await db.get(Student, student_id)
    if student is None:
        raise AppError(404, "Student not found", NOT_FOUND)
    user = await db.get(User, student.user_id)
    if user is None:
        raise AppError(404, "User not found", NOT_FOUND)

    user.status = UserStatus.disabled
    await create_notification(
        db,
        student_id=student.id,
        type=NotificationType.approval,
        message=f"Your registration was rejected. Reason: {payload.reason}",
        related_id=student.id,
    )
    await db.commit()
    await db.refresh(student)
    return ApprovalResult(student=await _detail(db, student), message="Registration rejected.")


async def _detail(db: AsyncSession, s: Student) -> StudentDetail:
    from app.models.academic_year import AcademicYear
    from app.models.school_class import SchoolClass

    user = await db.get(User, s.user_id)
    level = await db.get(Level, s.level_id) if s.level_id else None
    cls = await db.get(SchoolClass, s.current_class_id) if s.current_class_id else None
    year = await db.get(AcademicYear, s.academic_year_id) if s.academic_year_id else None
    return StudentDetail(
        id=s.id,
        user_id=s.user_id,
        student_code=s.student_code,
        full_name=s.full_name,
        age=s.age,
        phone=s.phone,
        level_id=s.level_id,
        current_class_id=s.current_class_id,
        academic_year_id=s.academic_year_id,
        email=user.email if user else "",
        status=user.status if user else UserStatus.pending,
        level_name=level.name if level else None,
        class_name=cls.name if cls else None,
        academic_year_label=year.label if year else None,
    )
