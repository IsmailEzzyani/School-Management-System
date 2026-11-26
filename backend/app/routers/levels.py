"""Levels router — CRUD (reads for any authenticated user, writes admin)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user, require_admin
from app.core.errors import CONFLICT, NOT_FOUND, AppError
from app.models.level import Level
from app.models.user import User
from app.schemas.level import LevelCreate, LevelOut, LevelUpdate

router = APIRouter(prefix="/levels", tags=["levels"])


@router.get("", response_model=list[LevelOut])
async def list_levels(db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> list[LevelOut]:
    result = await db.execute(select(Level).order_by(Level.id.asc()))
    return [LevelOut.model_validate(x) for x in result.scalars().all()]


@router.get("/{level_id}", response_model=LevelOut)
async def get_level(level_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> LevelOut:
    level = await db.get(Level, level_id)
    if level is None:
        raise AppError(404, "Level not found", NOT_FOUND)
    return LevelOut.model_validate(level)


@router.post("", response_model=LevelOut, status_code=201)
async def create_level(payload: LevelCreate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> LevelOut:
    existing = await db.execute(select(Level).where(Level.name == payload.name))
    if existing.scalars().first() is not None:
        raise AppError(409, "Level name already exists", CONFLICT)
    level = Level(name=payload.name)
    db.add(level)
    await db.commit()
    await db.refresh(level)
    return LevelOut.model_validate(level)


@router.patch("/{level_id}", response_model=LevelOut)
async def update_level(level_id: int, payload: LevelUpdate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> LevelOut:
    level = await db.get(Level, level_id)
    if level is None:
        raise AppError(404, "Level not found", NOT_FOUND)
    if payload.name is not None:
        clash = await db.execute(select(Level).where(Level.name == payload.name, Level.id != level_id))
        if clash.scalars().first() is not None:
            raise AppError(409, "Level name already exists", CONFLICT)
        level.name = payload.name
    await db.commit()
    await db.refresh(level)
    return LevelOut.model_validate(level)


@router.delete("/{level_id}", response_model=dict)
async def delete_level(level_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    level = await db.get(Level, level_id)
    if level is None:
        raise AppError(404, "Level not found", NOT_FOUND)
    await db.delete(level)
    await db.commit()
    return {"message": "Level deleted", "id": level_id}
