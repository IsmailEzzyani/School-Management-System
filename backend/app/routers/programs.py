"""Programs router — per class per semester; admin CRUD; read for all."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user, require_admin
from app.core.errors import NOT_FOUND, AppError
from app.models.enums import Semester
from app.models.program import Program
from app.models.user import User
from app.schemas.program import ProgramCreate, ProgramOut, ProgramUpdate

router = APIRouter(prefix="/programs", tags=["programs"])


@router.get("", response_model=list[ProgramOut])
async def list_programs(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
    class_id: int | None = Query(None),
    semester: Semester | None = Query(None),
) -> list[ProgramOut]:
    stmt = select(Program)
    if class_id is not None:
        stmt = stmt.where(Program.class_id == class_id)
    if semester is not None:
        stmt = stmt.where(Program.semester == semester)
    rows = (await db.execute(stmt)).scalars().all()
    return [ProgramOut.model_validate(p) for p in rows]


@router.get("/{program_id}", response_model=ProgramOut)
async def get_program(program_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> ProgramOut:
    p = await db.get(Program, program_id)
    if p is None:
        raise AppError(404, "Program not found", NOT_FOUND)
    return ProgramOut.model_validate(p)


@router.post("", response_model=ProgramOut, status_code=201)
async def create_program(payload: ProgramCreate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> ProgramOut:
    p = Program(class_id=payload.class_id, semester=payload.semester, subject_id=payload.subject_id, description=payload.description)
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return ProgramOut.model_validate(p)


@router.patch("/{program_id}", response_model=ProgramOut)
async def update_program(program_id: int, payload: ProgramUpdate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> ProgramOut:
    p = await db.get(Program, program_id)
    if p is None:
        raise AppError(404, "Program not found", NOT_FOUND)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(p, field, value)
    await db.commit()
    await db.refresh(p)
    return ProgramOut.model_validate(p)


@router.delete("/{program_id}", response_model=dict)
async def delete_program(program_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    p = await db.get(Program, program_id)
    if p is None:
        raise AppError(404, "Program not found", NOT_FOUND)
    await db.delete(p)
    await db.commit()
    return {"message": "Program deleted", "id": program_id}
