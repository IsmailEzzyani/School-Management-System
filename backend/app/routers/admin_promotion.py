"""Admin promotion router — preview + apply (Rule C)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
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
    result = await apply_promotion(
        db,
        source_academic_year_id=payload.academic_year_id,
        target_academic_year_id=payload.target_academic_year_id,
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

