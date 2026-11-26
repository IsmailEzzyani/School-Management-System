"""Shared enumerations for the domain model."""

from __future__ import annotations

from enum import Enum


class UserRole(str, Enum):
    student = "student"
    teacher = "teacher"
    admin = "admin"


class UserStatus(str, Enum):
    pending = "pending"
    active = "active"
    disabled = "disabled"


class Semester(str, Enum):
    S1 = "S1"
    S2 = "S2"


class EnrollmentResult(str, Enum):
    pending = "pending"
    passed = "passed"
    failed = "failed"


class NotificationType(str, Enum):
    homework = "homework"
    grade = "grade"
    feedback = "feedback"
    system = "system"
    approval = "approval"


class YearResultStatus(str, Enum):
    passed = "passed"
    failed = "failed"
