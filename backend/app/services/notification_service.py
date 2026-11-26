"""Notification creation helpers."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import NotificationType
from app.models.notification import Notification


async def create_notification(
    db: AsyncSession,
    student_id: int,
    type: NotificationType,
    message: str,
    related_id: int | None = None,
) -> Notification:
    notif = Notification(
        student_id=student_id,
        type=type,
        message=message,
        related_id=related_id,
        is_read=False,
    )
    db.add(notif)
    return notif


async def notify_class(
    db: AsyncSession,
    student_ids: list[int],
    type: NotificationType,
    message: str,
    related_id: int | None = None,
) -> int:
    """Create one notification per student. Returns count created."""
    for sid in student_ids:
        await create_notification(db, sid, type, message, related_id)
    return len(student_ids)
