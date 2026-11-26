"""Seed script.

Creates:
- 1 admin (credentials from env ADMIN_EMAIL / ADMIN_PASSWORD / ADMIN_FULL_NAME)
- sample levels (Year 1 .. Year 12)
- a current academic year (2025-2026, weights 0.4/0.6, passing 10.0)
- sample subjects
- sample classes
- 1 demo teacher (code TCH-0001, temp password, must change on first login)
- demo students in mixed states (some active, one pending)

Idempotent: re-running skips existing rows. Run AFTER `alembic upgrade head`.

Usage:  python seed.py
"""

from __future__ import annotations

import asyncio
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select

from app.core.config import settings
from app.core.db import AsyncSessionLocal
from app.core.security import hash_password
from app.models.academic_year import AcademicYear
from app.models.admin import Admin
from app.models.enums import UserRole, UserStatus
from app.models.level import Level
from app.models.school_class import SchoolClass
from app.models.student import Student
from app.models.subject import Subject
from app.models.teacher import Teacher
from app.models.teacher_assignment import TeacherAssignment
from app.models.user import User

LEVELS = [f"Year {i}" for i in range(1, 13)]
SUBJECTS = [
    ("Mathematics", Decimal("2")),
    ("English", Decimal("1")),
    ("Science", Decimal("1")),
    ("History", Decimal("1")),
    ("Geography", Decimal("1")),
    ("Physical Education", Decimal("1")),
]
DEMO_TEACHER_PASSWORD = "Teacher123!"


async def _get_or_create(db, model, filters: dict, defaults: dict):
    result = await db.execute(select(model).filter_by(**filters))
    obj = result.scalars().first()
    if obj is not None:
        return obj, False
    obj = model(**filters, **defaults)
    db.add(obj)
    await db.flush()
    return obj, True


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        # --- admin ---
        admin_email = settings.ADMIN_EMAIL.lower().strip()
        existing = await db.execute(select(User).where(func.lower(User.email) == admin_email))
        if existing.scalars().first() is None:
            admin_user = User(
                role=UserRole.admin,
                email=admin_email,
                password_hash=hash_password(settings.ADMIN_PASSWORD),
                status=UserStatus.active,
            )
            db.add(admin_user)
            await db.flush()
            db.add(Admin(user_id=admin_user.id, full_name=settings.ADMIN_FULL_NAME))
            print(f"  created admin {admin_email}")
        else:
            print("  admin already exists")

        # --- levels ---
        levels = []
        for name in LEVELS:
            level, _ = await _get_or_create(db, Level, {"name": name}, {})
            levels.append(level)

        # --- academic year ---
        year, created = await _get_or_create(
            db,
            AcademicYear,
            {"label": "2025-2026"},
            {
                "start_date": date(2025, 9, 1),
                "end_date": date(2026, 6, 30),
                "is_current": True,
                "weight_s1": Decimal("0.4"),
                "weight_s2": Decimal("0.6"),
                "passing_mark": Decimal("10.0"),
            },
        )
        if created:
            # only one current year
            others = await db.execute(select(AcademicYear).where(AcademicYear.id != year.id))
            for other in others.scalars().all():
                other.is_current = False

        # --- subjects ---
        subjects = []
        for name, coef in SUBJECTS:
            subj, _ = await _get_or_create(db, Subject, {"name": name}, {"coefficient": coef})
            subjects.append(subj)

        # --- classes (a couple per level in current year) ---
        classes = []
        for level in levels[:3]:
            for suffix in ("A", "B"):
                name = f"{level.name.split()[-1]}-{suffix}"
                cls, _ = await _get_or_create(
                    db,
                    SchoolClass,
                    {"name": name, "academic_year_id": year.id},
                    {"level_id": level.id, "capacity": 30},
                )
                classes.append(cls)

        # --- demo teacher ---
        teacher_user, _ = await _get_or_create(
            db,
            User,
            {"email": "teacher@school.local"},
            {"role": UserRole.teacher, "password_hash": hash_password(DEMO_TEACHER_PASSWORD), "status": UserStatus.active, "must_change_password": True},
        )
        teacher, _ = await _get_or_create(
            db, Teacher, {"teacher_code": "TCH-0001"}, {"user_id": teacher_user.id, "full_name": "Demo Teacher", "phone": "000-000"}
        )
        # assign teacher to first class, first subject
        if classes:
            cls = classes[0]
            exists = await db.execute(
                select(TeacherAssignment).where(
                    TeacherAssignment.teacher_id == teacher.id,
                    TeacherAssignment.class_id == cls.id,
                    TeacherAssignment.subject_id == subjects[0].id,
                )
            )
            if exists.scalars().first() is None:
                db.add(TeacherAssignment(teacher_id=teacher.id, class_id=cls.id, subject_id=subjects[0].id))

        # --- demo students (mixed states) ---
        first_class = classes[0] if classes else None
        first_level = levels[0]

        # active student
        su, _ = await _get_or_create(
            db, User, {"email": "student@school.local"}, {"role": UserRole.student, "password_hash": hash_password("Student123!"), "status": UserStatus.active}
        )
        await _get_or_create(
            db,
            Student,
            {"student_code": "STU-2026-0001"},
            {
                "user_id": su.id,
                "full_name": "Demo Student",
                "age": 11,
                "phone": "111",
                "level_id": first_level.id,
                "current_class_id": first_class.id if first_class else None,
                "academic_year_id": year.id,
            },
        )

        # pending student (registered, awaiting approval)
        pu, _ = await _get_or_create(
            db, User, {"email": "pending@school.local"}, {"role": UserRole.student, "password_hash": hash_password("Student123!"), "status": UserStatus.pending}
        )
        await _get_or_create(
            db,
            Student,
            {"student_code": "STU-2026-0002"},
            {"user_id": pu.id, "full_name": "Pending Student", "age": 10, "phone": "222", "level_id": None, "current_class_id": None, "academic_year_id": None},
        )

        await db.commit()
        print("Seed complete.")


if __name__ == "__main__":
    asyncio.run(seed())
