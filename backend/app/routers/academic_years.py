"""Academic years router — CRUD, set current, configure weights/pass mark."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user, require_admin
from app.core.errors import CONFLICT, NOT_FOUND, VALIDATION_ERROR, AppError
from app.models.academic_year import AcademicYear
from app.models.user import User
from app.schemas.academic_year import AcademicYearCreate, AcademicYearOut, AcademicYearUpdate
from app.services.grades_service import validate_weights_sum_to_one

router = APIRouter(prefix="/academic-years", tags=["academic-years"])


def _validate_weights(w1: Decimal, w2: Decimal) -> None:
    try:
        validate_weights_sum_to_one(w1, w2)
    except ValueError as exc:
        raise AppError(400, str(exc), VALIDATION_ERROR) from exc


@router.get("", response_model=list[AcademicYearOut])
async def list_years(db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> list[AcademicYearOut]:
    result = await db.execute(select(AcademicYear).order_by(AcademicYear.start_date.desc()))
    return [AcademicYearOut.model_validate(x) for x in result.scalars().all()]


@router.get("/current", response_model=AcademicYearOut | None)
async def current_year(db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> AcademicYearOut | None:
    result = await db.execute(select(AcademicYear).where(AcademicYear.is_current.is_(True)))
    year = result.scalars().first()
    return AcademicYearOut.model_validate(year) if year else None


@router.get("/{year_id}", response_model=AcademicYearOut)
async def get_year(year_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> AcademicYearOut:
    year = await db.get(AcademicYear, year_id)
    if year is None:
        raise AppError(404, "Academic year not found", NOT_FOUND)
    return AcademicYearOut.model_validate(year)


@router.post("", response_model=AcademicYearOut, status_code=201)
async def create_year(payload: AcademicYearCreate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> AcademicYearOut:
    _validate_weights(payload.weight_s1, payload.weight_s2)
    clash = await db.execute(select(AcademicYear).where(AcademicYear.label == payload.label))
    if clash.scalars().first() is not None:
        raise AppError(409, "Academic year label already exists", CONFLICT)
    year = AcademicYear(
        label=payload.label,
        start_date=payload.start_date,
        end_date=payload.end_date,
        is_current=payload.is_current,
        weight_s1=payload.weight_s1,
        weight_s2=payload.weight_s2,
        passing_mark=payload.passing_mark,
    )
    db.add(year)
    if payload.is_current:
        await db.flush()
        await _clear_current(db, keep_id=year.id)
    await db.commit()
    await db.refresh(year)
    return AcademicYearOut.model_validate(year)


@router.patch("/{year_id}", response_model=AcademicYearOut)
async def update_year(year_id: int, payload: AcademicYearUpdate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> AcademicYearOut:
    year = await db.get(AcademicYear, year_id)
    if year is None:
        raise AppError(404, "Academic year not found", NOT_FOUND)

    new_w1 = payload.weight_s1 if payload.weight_s1 is not None else year.weight_s1
    new_w2 = payload.weight_s2 if payload.weight_s2 is not None else year.weight_s2
    _validate_weights(new_w1, new_w2)

    if payload.label is not None:
        clash = await db.execute(select(AcademicYear).where(AcademicYear.label == payload.label, AcademicYear.id != year_id))
        if clash.scalars().first() is not None:
            raise AppError(409, "Academic year label already exists", CONFLICT)
        year.label = payload.label
    if payload.start_date is not None:
        year.start_date = payload.start_date
    if payload.end_date is not None:
        year.end_date = payload.end_date
    if payload.weight_s1 is not None:
        year.weight_s1 = payload.weight_s1
    if payload.weight_s2 is not None:
        year.weight_s2 = payload.weight_s2
    if payload.passing_mark is not None:
        year.passing_mark = payload.passing_mark
    if payload.is_current is not None:
        year.is_current = payload.is_current
        if payload.is_current:
            await _clear_current(db, keep_id=year.id)

    await db.commit()
    await db.refresh(year)
    return AcademicYearOut.model_validate(year)


@router.post("/{year_id}/set-current", response_model=AcademicYearOut)
async def set_current(year_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> AcademicYearOut:
    year = await db.get(AcademicYear, year_id)
    if year is None:
        raise AppError(404, "Academic year not found", NOT_FOUND)
    await _clear_current(db, keep_id=year.id)
    year.is_current = True
    await db.commit()
    await db.refresh(year)
    return AcademicYearOut.model_validate(year)


@router.delete("/{year_id}", response_model=dict)
async def delete_year(year_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    year = await db.get(AcademicYear, year_id)
    if year is None:
        raise AppError(404, "Academic year not found", NOT_FOUND)
    await db.delete(year)
    await db.commit()
    return {"message": "Academic year deleted", "id": year_id}


async def _clear_current(db: AsyncSession, keep_id: int) -> None:
    await db.execute(update(AcademicYear).where(AcademicYear.id != keep_id).values(is_current=False))
