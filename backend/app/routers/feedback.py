"""Feedback router — private teacher comments on students."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_teacher
from app.core.errors import NOT_FOUND, AppError
from app.models.enums import NotificationType
from app.models.feedback import Feedback
from app.models.student import Student
from app.models.teacher import Teacher
from app.models.user import User
from app.schemas.feedback import FeedbackCreate, FeedbackOut
from app.services.notification_service import create_notification

router = APIRouter(prefix="/feedback", tags=["feedback"])


async def _current_teacher(db: AsyncSession, user: User) -> Teacher:
    t = (await db.execute(select(Teacher).where(Teacher.user_id == user.id))).scalars().first()
    if t is None:
        raise AppError(404, "Teacher profile not found", NOT_FOUND)
    return t


@router.post("", response_model=FeedbackOut, status_code=201)
async def create_feedback(payload: FeedbackCreate, db: AsyncSession = Depends(get_db), user: User = Depends(require_teacher)) -> FeedbackOut:
    teacher = await _current_teacher(db, user)
    student = await db.get(Student, payload.student_id)
    if student is None:
        raise AppError(404, "Student not found", NOT_FOUND)
    f = Feedback(teacher_id=teacher.id, student_id=payload.student_id, text=payload.text)
    db.add(f)
    await db.flush()
    await create_notification(
        db,
        student_id=student.id,
        type=NotificationType.feedback,
        message="You received new private feedback from your teacher.",
        related_id=f.id,
    )
    await db.commit()
    await db.refresh(f)
    return FeedbackOut.model_validate(f)


@router.get("/teacher/mine", response_model=list[FeedbackOut])
async def my_given_feedback(db: AsyncSession = Depends(get_db), user: User = Depends(require_teacher)) -> list[FeedbackOut]:
    teacher = await _current_teacher(db, user)
    rows = (await db.execute(select(Feedback).where(Feedback.teacher_id == teacher.id).order_by(Feedback.created_at.desc()))).scalars().all()
    return [FeedbackOut.model_validate(f) for f in rows]


@router.get("/student/{student_id}", response_model=list[FeedbackOut])
async def student_feedback(student_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(require_teacher)) -> list[FeedbackOut]:
    rows = (await db.execute(select(Feedback).where(Feedback.student_id == student_id).order_by(Feedback.created_at.desc()))).scalars().all()
    return [FeedbackOut.model_validate(f) for f in rows]
