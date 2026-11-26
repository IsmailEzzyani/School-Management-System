"""Generated human-readable codes: student_code + teacher_code.

No DB sequences (keeps us portable to SQLite for tests); we compute the next
number from the maximum existing numeric suffix.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.student import Student
from app.models.teacher import Teacher


def _next_number(existing: list[str], prefix: str, width: int) -> int:
    best = 0
    for code in existing:
        if not code:
            continue
        # numeric part = trailing digits
        digits = ""
        for ch in reversed(code):
            if ch.isdigit():
                digits = ch + digits
            else:
                break
        if digits:
            best = max(best, int(digits))
    return best + 1


async def generate_student_code(db: AsyncSession) -> str:
    """e.g. STU-2026-0001."""
    year = datetime.now(timezone.utc).year
    result = await db.execute(select(Student.student_code))
    existing = [row[0] for row in result.all()]
    # Only consider codes for this year's sequence.
    this_year = [c for c in existing if c and c.startswith(f"STU-{year}-")]
    n = _next_number(this_year, f"STU-{year}-", 4)
    return f"STU-{year}-{n:04d}"


async def generate_teacher_code(db: AsyncSession) -> str:
    """e.g. TCH-0001."""
    result = await db.execute(select(func.count()).select_from(Teacher))
    # numeric suffix scan for robustness
    rows = await db.execute(select(Teacher.teacher_code))
    existing = [row[0] for row in rows.all()]
    n = _next_number(existing, "TCH-", 4)
    return f"TCH-{n:04d}"
