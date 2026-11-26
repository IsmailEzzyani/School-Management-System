"""Admin promotion router — preview + apply (Rule C)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
from app.core.errors import NOT_FOUND, VALIDATION_ERROR, AppError
from app.models.academic_year import AcademicYear
from app.models.user import User
from app.models.year_result import YearResult
from app.schemas.promotion import (
    PromotionApplyRequest,
    PromotionApplyResponse,
    PromotionPreview,
    PromotionPreviewItem,
    YearResultOut,
)
from app.services.promotion_service import (
    ApplyOverride,
    _already_promoted,
    apply_promotion,
    promotion_preview,
)

router = APIRouter(prefix="/admin/promotion", tags=["admin"])


@router.get("/preview", response_model=PromotionPreview)
async def preview(
    academic_year_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> PromotionPreview:
    year, items = await promotion_preview(db, academic_year_id)
    already = await _already_promoted(db, academic_year_id)
    return PromotionPreview(
        academic_year_id=year.id,
        academic_year_label=year.label,
        passing_mark=year.passing_mark,
        weight_s1=year.weight_s1,
        weight_s2=year.weight_s2,
        already_applied=already,
        items=[PromotionPreviewItem(**vars(i)) for i in items],
    )


@router.post("/apply", response_model=PromotionApplyResponse)
async def apply(payload: PromotionApplyRequest, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> PromotionApplyResponse:
    overrides = [ApplyOverride(student_id=o.student_id, result=o.result) for o in payload.overrides]
    target_id = await _resolve_target_year(db, payload.academic_year_id, payload.target_academic_year_id)
    result = await apply_promotion(
        db,
        source_academic_year_id=payload.academic_year_id,
        target_academic_year_id=target_id,
        overrides=overrides,
        include_incomplete=payload.include_incomplete,
    )
    await db.commit()
    return PromotionApplyResponse(
        source_academic_year_id=result.source_academic_year_id,
        target_academic_year_id=result.target_academic_year_id,
        promoted=result.promoted,
        repeated=result.repeated,
        skipped_incomplete=result.skipped_incomplete,
        assignments={str(k): v for k, v in result.assignments.items()},
    )


@router.get("/year-results", response_model=list[YearResultOut])
async def year_results(
    academic_year_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[YearResultOut]:
    rows = (
        await db.execute(select(YearResult).where(YearResult.academic_year_id == academic_year_id).order_by(YearResult.id.asc()))
    ).scalars().all()
    return [
        YearResultOut(
            id=r.id,
            student_id=r.student_id,
            academic_year_id=r.academic_year_id,
            s1_average=r.s1_average,
            s2_average=r.s2_average,
            year_average=r.year_average,
            status=r.status,
            decided_at=r.decided_at.isoformat(),
        )
        for r in rows
    ]



async def _resolve_target_year(db: AsyncSession, source_id: int, target_id: int | None) -> int:
    if target_id is not None:
        return target_id
    source = await db.get(AcademicYear, source_id)
    # pick an existing later year
    later = await db.execute(
        select(AcademicYear).where(AcademicYear.id != source_id).order_by(AcademicYear.start_date.asc())
    )
    for cand in later.scalars().all():
        if source is None or cand.start_date >= source.end_date:
            return cand.id
    # auto-create next year
    if source is not None:
        end_year = source.end_date.year
        label = f"{end_year}-{end_year + 1}"
        new_year = AcademicYear(
            label=label,
            start_date=source.end_date,
            end_date=source.end_date.replace(year=end_year + 1),
            is_current=False,
        )
        db.add(new_year)
        await db.flush()
        return new_year.id
    raise AppError(400, "No target academic year available.", VALIDATION_ERROR)

