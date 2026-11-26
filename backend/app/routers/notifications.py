"""Notifications router — student notifications + admin broadcast."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user, require_admin
from app.core.errors import NOT_FOUND, AppError
from app.models.enums import NotificationType
from app.models.notification import Notification
from app.models.student import Student
from app.models.user import User
from app.schemas.common import Page, paginate
from app.schemas.notification import NotificationBroadcast, NotificationOut, UnreadCount
from app.services.notification_service import notify_class

router = APIRouter(prefix="/notifications", tags=["notifications"])


async def _student_id_for_user(db: AsyncSession, user: User) -> int:
    s = (await db.execute(select(Student).where(Student.user_id == user.id))).scalars().first()
    if s is None:
        raise AppError(404, "Student profile not found", NOT_FOUND)
    return s.id


@router.get("", response_model=Page[NotificationOut])
async def list_notifications(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    unread_only: bool = Query(False),
) -> Page[NotificationOut]:
    student_id = await _student_id_for_user(db, user)
    stmt = select(Notification).where(Notification.student_id == student_id)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    stmt = stmt.order_by(Notification.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).scalars().all()
    return paginate([NotificationOut.model_validate(n) for n in rows], total, page, page_size)


@router.get("/unread-count", response_model=UnreadCount)
async def unread_count(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> UnreadCount:
    student_id = await _student_id_for_user(db, user)
    count = (
        await db.execute(
            select(func.count()).select_from(Notification).where(
                Notification.student_id == student_id, Notification.is_read.is_(False)
            )
        )
    ).scalar_one()
    return UnreadCount(unread=count)


@router.post("/{notification_id}/read", response_model=NotificationOut)
async def mark_read(notification_id: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> NotificationOut:
    student_id = await _student_id_for_user(db, user)
    n = await db.get(Notification, notification_id)
    if n is None or n.student_id != student_id:
        raise AppError(404, "Notification not found", NOT_FOUND)
    n.is_read = True
    await db.commit()
    await db.refresh(n)
    return NotificationOut.model_validate(n)


@router.post("/read-all", response_model=dict)
async def mark_all_read(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    student_id = await _student_id_for_user(db, user)
    rows = (await db.execute(select(Notification).where(Notification.student_id == student_id, Notification.is_read.is_(False)))).scalars().all()
    for n in rows:
        n.is_read = True
    await db.commit()
    return {"marked": len(rows)}


@router.post("/broadcast", response_model=dict)
async def broadcast(payload: NotificationBroadcast, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    """Admin broadcast to a whole class."""
    student_ids = list((await db.execute(select(Student.id).where(Student.current_class_id == payload.class_id))).scalars().all())
    count = await notify_class(db, student_ids, payload.type, payload.message)
    await db.commit()
    return {"sent": count}

