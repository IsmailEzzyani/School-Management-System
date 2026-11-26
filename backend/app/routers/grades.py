"""Grades router — teacher add/edit/delete; grade notifications."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user, require_teacher
from app.core.errors import NOT_FOUND, VALIDATION_ERROR, AppError
from app.models.enums import NotificationType, UserRole
from app.models.grade import Grade
from app.models.student import Student
from app.models.subject import Subject
from app.models.teacher import Teacher
from app.models.user import User
from app.schemas.grade import GradeCreate, GradeOut, GradeUpdate
from app.services.notification_service import create_notification

router = APIRouter(prefix="/grades", tags=["grades"])


async def _current_teacher(db: AsyncSession, user: User) -> Teacher:
    t = (await db.execute(select(Teacher).where(Teacher.user_id == user.id))).scalars().first()
    if t is None:
        raise AppError(404, "Teacher profile not found", NOT_FOUND)
    return t


@router.get("", response_model=list[GradeOut])
async def list_grades(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
    student_id: int | None = Query(None),
    class_id: int | None = Query(None),
    subject_id: int | None = Query(None),
    semester: str | None = Query(None),
) -> list[GradeOut]:
    stmt = select(Grade)
    if student_id is not None:
        stmt = stmt.where(Grade.student_id == student_id)
    if class_id is not None:
        stmt = stmt.where(Grade.class_id == class_id)
    if subject_id is not None:
        stmt = stmt.where(Grade.subject_id == subject_id)
    if semester is not None:
        stmt = stmt.where(Grade.semester == semester)
    # students can only see their own grades
    if user.role == UserRole.student:
        s = (await db.execute(select(Student).where(Student.user_id == user.id))).scalars().first()
        stmt = stmt.where(Grade.student_id == (s.id if s else -1))
    stmt = stmt.order_by(Grade.created_at.desc())
    rows = (await db.execute(stmt)).scalars().all()
    return [GradeOut.model_validate(g) for g in rows]


@router.post("", response_model=GradeOut, status_code=201)
async def create_grade(payload: GradeCreate, db: AsyncSession = Depends(get_db), user: User = Depends(require_teacher)) -> GradeOut:
    teacher = await _current_teacher(db, user)
    student = await db.get(Student, payload.student_id)
    if student is None:
        raise AppError(404, "Student not found", NOT_FOUND)
    if await db.get(Subject, payload.subject_id) is None:
        raise AppError(404, "Subject not found", NOT_FOUND)
    if not (0 <= payload.score <= 20):
        raise AppError(400, "score must be between 0 and 20", VALIDATION_ERROR)

    grade = Grade(
        student_id=payload.student_id,
        subject_id=payload.subject_id,
        class_id=payload.class_id,
        teacher_id=teacher.id,
        semester=payload.semester,
        score=payload.score,
        comment=payload.comment,
    )
    db.add(grade)
    await db.flush()

    await create_notification(
        db,
        student_id=student.id,
        type=NotificationType.grade,
        message=f"New grade in {payload.semester.value}: {payload.score}/20.",
        related_id=grade.id,
    )
    await db.commit()
    await db.refresh(grade)
    return GradeOut.model_validate(grade)


@router.patch("/{grade_id}", response_model=GradeOut)
async def update_grade(grade_id: int, payload: GradeUpdate, db: AsyncSession = Depends(get_db), user: User = Depends(require_teacher)) -> GradeOut:
    grade = await db.get(Grade, grade_id)
    if grade is None:
        raise AppError(404, "Grade not found", NOT_FOUND)
    teacher = await _current_teacher(db, user)
    if grade.teacher_id != teacher.id and user.role != UserRole.admin:
        raise AppError(403, "Cannot edit another teacher's grade", "FORBIDDEN")
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(grade, field, value)
    await db.commit()
    await db.refresh(grade)
    return GradeOut.model_validate(grade)


@router.delete("/{grade_id}", response_model=dict)
async def delete_grade(grade_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(require_teacher)) -> dict:
    grade = await db.get(Grade, grade_id)
    if grade is None:
        raise AppError(404, "Grade not found", NOT_FOUND)
    teacher = await _current_teacher(db, user)
    if grade.teacher_id != teacher.id and user.role != UserRole.admin:
        raise AppError(403, "Cannot delete another teacher's grade", "FORBIDDEN")
    await db.delete(grade)
    await db.commit()
    return {"message": "Grade deleted", "id": grade_id}

