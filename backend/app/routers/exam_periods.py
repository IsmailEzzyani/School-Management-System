"""Exam periods router — per class per semester; admin CRUD; read for all."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user, require_admin
from app.core.errors import NOT_FOUND, AppError
from app.models.enums import Semester
from app.models.exam_period import ExamPeriod
from app.models.user import User
from app.schemas.exam_period import ExamPeriodCreate, ExamPeriodOut, ExamPeriodUpdate

router = APIRouter(prefix="/exam-periods", tags=["exam-periods"])


@router.get("", response_model=list[ExamPeriodOut])
async def list_exam_periods(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
    class_id: int | None = Query(None),
    semester: Semester | None = Query(None),
) -> list[ExamPeriodOut]:
    stmt = select(ExamPeriod)
    if class_id is not None:
        stmt = stmt.where(ExamPeriod.class_id == class_id)
    if semester is not None:
        stmt = stmt.where(ExamPeriod.semester == semester)
    rows = (await db.execute(stmt.order_by(ExamPeriod.start_date.asc()))).scalars().all()
    return [ExamPeriodOut.model_validate(e) for e in rows]


@router.get("/{exam_id}", response_model=ExamPeriodOut)
async def get_exam(exam_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> ExamPeriodOut:
    e = await db.get(ExamPeriod, exam_id)
    if e is None:
        raise AppError(404, "Exam period not found", NOT_FOUND)
    return ExamPeriodOut.model_validate(e)


@router.post("", response_model=ExamPeriodOut, status_code=201)
async def create_exam(payload: ExamPeriodCreate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> ExamPeriodOut:
    e = ExamPeriod(
        class_id=payload.class_id,
        semester=payload.semester,
        start_date=payload.start_date,
        end_date=payload.end_date,
        label=payload.label,
    )
    db.add(e)
    await db.commit()
    await db.refresh(e)
    return ExamPeriodOut.model_validate(e)


@router.patch("/{exam_id}", response_model=ExamPeriodOut)
async def update_exam(exam_id: int, payload: ExamPeriodUpdate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> ExamPeriodOut:
    e = await db.get(ExamPeriod, exam_id)
    if e is None:
        raise AppError(404, "Exam period not found", NOT_FOUND)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(e, field, value)
    await db.commit()
    await db.refresh(e)
    return ExamPeriodOut.model_validate(e)


@router.delete("/{exam_id}", response_model=dict)
async def delete_exam(exam_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    e = await db.get(ExamPeriod, exam_id)
    if e is None:
        raise AppError(404, "Exam period not found", NOT_FOUND)
    await db.delete(e)
    await db.commit()
    return {"message": "Exam period deleted", "id": exam_id}
