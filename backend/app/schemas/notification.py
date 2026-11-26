"""Notification schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app.models.enums import NotificationType


class NotificationOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    student_id: int
    type: NotificationType
    message: str
    related_id: int | None
    is_read: bool
    created_at: datetime


class NotificationBroadcast(BaseModel):
    class_id: int
    message: str
    type: NotificationType = NotificationType.system


class UnreadCount(BaseModel):
    unread: int
