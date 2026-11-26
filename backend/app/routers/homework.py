"""Homework router — teacher create/edit/delete; notify class; student view."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user, require_teacher
from app.core.errors import NOT_FOUND, AppError
from app.models.enrollment import Enrollment
from app.models.enums import NotificationType, UserRole
from app.models.homework import Homework
from app.models.student import Student
from app.models.teacher import Teacher
from app.models.user import User
from app.schemas.homework import HomeworkCreate, HomeworkOut, HomeworkUpdate
from app.services.notification_service import notify_class

router = APIRouter(prefix="/homework", tags=["homework"])


async def _current_teacher(db: AsyncSession, user: User) -> Teacher:
    t = (await db.execute(select(Teacher).where(Teacher.user_id == user.id))).scalars().first()
    if t is None:
        raise AppError(404, "Teacher profile not found", NOT_FOUND)
    return t


async def _class_student_ids(db: AsyncSession, class_id: int) -> list[int]:
    current = (await db.execute(select(Student.id).where(Student.current_class_id == class_id))).scalars().all()
    enrolled = (await db.execute(select(Enrollment.student_id).where(Enrollment.class_id == class_id))).scalars().all()
    return sorted(set(current) | set(enrolled))


@router.get("", response_model=list[HomeworkOut])
async def list_homework(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
    class_id: int | None = Query(None),
    mine: bool = Query(False),
) -> list[HomeworkOut]:
    stmt = select(Homework)
    if class_id is not None:
        stmt = stmt.where(Homework.class_id == class_id)
    if mine and user.role == UserRole.teacher:
        t = (await db.execute(select(Teacher).where(Teacher.user_id == user.id))).scalars().first()
        stmt = stmt.where(Homework.teacher_id == (t.id if t else -1))
    if user.role == UserRole.student:
        s = (await db.execute(select(Student).where(Student.user_id == user.id))).scalars().first()
        stmt = stmt.where(Homework.class_id == (s.current_class_id if s else -1))
    stmt = stmt.order_by(Homework.due_date.asc())
    rows = (await db.execute(stmt)).scalars().all()
    return [HomeworkOut.model_validate(h) for h in rows]


@router.get("/{homework_id}", response_model=HomeworkOut)
async def get_homework(homework_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> HomeworkOut:
    h = await db.get(Homework, homework_id)
    if h is None:
        raise AppError(404, "Homework not found", NOT_FOUND)
    return HomeworkOut.model_validate(h)


@router.post("", response_model=HomeworkOut, status_code=201)
async def create_homework(payload: HomeworkCreate, db: AsyncSession = Depends(get_db), user: User = Depends(require_teacher)) -> HomeworkOut:
    teacher = await _current_teacher(db, user)
    h = Homework(
        teacher_id=teacher.id,
        class_id=payload.class_id,
        subject_id=payload.subject_id,
        title=payload.title,
        description=payload.description,
        due_date=payload.due_date,
    )
    db.add(h)
    await db.flush()

    # one notification per student in the class
    student_ids = await _class_student_ids(db, payload.class_id)
    await notify_class(
        db,
        student_ids,
        NotificationType.homework,
        f"New homework: {payload.title} (due {payload.due_date.isoformat()})",
        related_id=h.id,
    )
    await db.commit()
    await db.refresh(h)
    return HomeworkOut.model_validate(h)


@router.patch("/{homework_id}", response_model=HomeworkOut)
async def update_homework(homework_id: int, payload: HomeworkUpdate, db: AsyncSession = Depends(get_db), user: User = Depends(require_teacher)) -> HomeworkOut:
    h = await db.get(Homework, homework_id)
    if h is None:
        raise AppError(404, "Homework not found", NOT_FOUND)
    teacher = await _current_teacher(db, user)
    if h.teacher_id != teacher.id and user.role != UserRole.admin:
        raise AppError(403, "Cannot edit another teacher's homework", "FORBIDDEN")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(h, field, value)
    await db.commit()
    await db.refresh(h)
    return HomeworkOut.model_validate(h)


@router.delete("/{homework_id}", response_model=dict)
async def delete_homework(homework_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(require_teacher)) -> dict:
    h = await db.get(Homework, homework_id)
    if h is None:
        raise AppError(404, "Homework not found", NOT_FOUND)
    teacher = await _current_teacher(db, user)
    if h.teacher_id != teacher.id and user.role != UserRole.admin:
        raise AppError(403, "Cannot delete another teacher's homework", "FORBIDDEN")
    await db.delete(h)
    await db.commit()
    return {"message": "Homework deleted", "id": homework_id}
