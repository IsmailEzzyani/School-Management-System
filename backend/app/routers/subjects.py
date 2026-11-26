"""Subjects router — CRUD with coefficients."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user, require_admin
from app.core.errors import CONFLICT, NOT_FOUND, AppError
from app.models.subject import Subject
from app.models.user import User
from app.schemas.subject import SubjectCreate, SubjectOut, SubjectUpdate

router = APIRouter(prefix="/subjects", tags=["subjects"])


@router.get("", response_model=list[SubjectOut])
async def list_subjects(db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> list[SubjectOut]:
    result = await db.execute(select(Subject).order_by(Subject.name.asc()))
    return [SubjectOut.model_validate(x) for x in result.scalars().all()]


@router.get("/{subject_id}", response_model=SubjectOut)
async def get_subject(subject_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> SubjectOut:
    s = await db.get(Subject, subject_id)
    if s is None:
        raise AppError(404, "Subject not found", NOT_FOUND)
    return SubjectOut.model_validate(s)


@router.post("", response_model=SubjectOut, status_code=201)
async def create_subject(payload: SubjectCreate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> SubjectOut:
    clash = await db.execute(select(Subject).where(Subject.name == payload.name))
    if clash.scalars().first() is not None:
        raise AppError(409, "Subject name already exists", CONFLICT)
    s = Subject(name=payload.name, coefficient=payload.coefficient)
    db.add(s)
    await db.commit()
    await db.refresh(s)
    return SubjectOut.model_validate(s)


@router.patch("/{subject_id}", response_model=SubjectOut)
async def update_subject(subject_id: int, payload: SubjectUpdate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> SubjectOut:
    s = await db.get(Subject, subject_id)
    if s is None:
        raise AppError(404, "Subject not found", NOT_FOUND)
    if payload.name is not None:
        clash = await db.execute(select(Subject).where(Subject.name == payload.name, Subject.id != subject_id))
        if clash.scalars().first() is not None:
            raise AppError(409, "Subject name already exists", CONFLICT)
        s.name = payload.name
    if payload.coefficient is not None:
        s.coefficient = payload.coefficient
    await db.commit()
    await db.refresh(s)
    return SubjectOut.model_validate(s)


@router.delete("/{subject_id}", response_model=dict)
async def delete_subject(subject_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    s = await db.get(Subject, subject_id)
    if s is None:
        raise AppError(404, "Subject not found", NOT_FOUND)
    await db.delete(s)
    await db.commit()
    return {"message": "Subject deleted", "id": subject_id}
