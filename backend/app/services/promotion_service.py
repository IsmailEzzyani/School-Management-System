"""Rule C — end-of-year promotion preview + apply.

A promotion runs FROM a source academic year TO a target academic year.
- preview(): compute per-student averages + projected result (no mutation).
- apply(): create YearResult rows, move students, assign classes via Rule A.

Promotion is idempotent per source academic year: once applied (YearResult rows
exist for the source year), re-running is blocked with a clear message.
Historical enrollments/grades are never deleted.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import CONFLICT, NOT_FOUND, VALIDATION_ERROR, AppError
from app.models.academic_year import AcademicYear
from app.models.enrollment import Enrollment
from app.models.enums import EnrollmentResult, UserStatus, YearResultStatus
from app.models.level import Level
from app.models.school_class import SchoolClass
from app.models.student import Student
from app.models.user import User
from app.models.year_result import YearResult
from app.services.assignment_service import assign_alphabetically, sort_students_by_name
from app.services.grades_service import is_passed
from app.services.results_service import student_year_average

INCOMPLETE = "incomplete"
PASSED = "passed"
FAILED = "failed"


@dataclass
class PreviewItem:
    student_id: int
    student_code: str
    full_name: str
    class_id: int | None
    class_name: str | None
    level_id: int | None
    level_name: str | None
    s1_average: Decimal | None
    s2_average: Decimal | None
    year_average: Decimal | None
    incomplete: bool
    projected_result: str  # passed | failed | incomplete
    target_level_id: int | None = None
    target_level_name: str | None = None


@dataclass
class ApplyOverride:
    student_id: int
    result: str  # passed | failed


@dataclass
class ApplyResult:
    source_academic_year_id: int
    target_academic_year_id: int
    promoted: int
    repeated: int
    skipped_incomplete: int
    assignments: dict[int, int | None] = field(default_factory=dict)


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


async def _next_level(db: AsyncSession, current_level_id: int | None) -> Level | None:
    """The next higher Level row (lowest id greater than current)."""
    if current_level_id is None:
        return None
    result = await db.execute(
        select(Level).where(Level.id > current_level_id).order_by(Level.id.asc())
    )
    return result.scalars().first()


async def _level(db: AsyncSession, level_id: int | None) -> Level | None:
    if level_id is None:
        return None
    return await db.get(Level, level_id)


async def _enrolled_students(db: AsyncSession, academic_year_id: int) -> list[Student]:
    """Active students enrolled in (or assigned to) the given academic year."""
    enrolled_ids = (
        await db.execute(
            select(Enrollment.student_id).where(Enrollment.academic_year_id == academic_year_id)
        )
    ).scalars().all()
    assigned_ids = (
        await db.execute(select(Student.id).where(Student.academic_year_id == academic_year_id))
    ).scalars().all()
    ids = sorted(set(enrolled_ids) | set(assigned_ids))
    if not ids:
        return []
    result = await db.execute(
        select(Student)
        .join(User, Student.user_id == User.id)
        .where(Student.id.in_(ids))
        .where(User.status == UserStatus.active)
        .order_by(Student.full_name.asc())
    )
    return list(result.scalars().all())


async def _class_name(db: AsyncSession, class_id: int | None) -> str | None:
    if class_id is None:
        return None
    cls = await db.get(SchoolClass, class_id)
    return cls.name if cls else None


async def _student_class_in_year(db: AsyncSession, student_id: int, academic_year_id: int) -> int | None:
    result = await db.execute(
        select(Enrollment.class_id).where(
            Enrollment.student_id == student_id,
            Enrollment.academic_year_id == academic_year_id,
        )
    )
    row = result.first()
    return row[0] if row else None


async def _already_promoted(db: AsyncSession, source_academic_year_id: int) -> bool:
    result = await db.execute(
        select(YearResult.id).where(YearResult.academic_year_id == source_academic_year_id).limit(1)
    )
    return result.first() is not None


async def _occupancy(db: AsyncSession, academic_year_id: int, class_ids: list[int]) -> dict[int, int]:
    if not class_ids:
        return {}
    rows = await db.execute(
        select(Enrollment.class_id).where(
            Enrollment.academic_year_id == academic_year_id,
            Enrollment.class_id.in_(class_ids),
        )
    )
    counts: dict[int, int] = {}
    for (cid,) in rows.all():
        counts[cid] = counts.get(cid, 0) + 1
    return counts


# --------------------------------------------------------------------------
# preview
# --------------------------------------------------------------------------


async def promotion_preview(db: AsyncSession, source_academic_year_id: int) -> tuple[AcademicYear, list[PreviewItem]]:
    year = await db.get(AcademicYear, source_academic_year_id)
    if year is None:
        raise AppError(404, "Academic year not found", NOT_FOUND)

    students = await _enrolled_students(db, source_academic_year_id)
    passing_mark = year.passing_mark
    items: list[PreviewItem] = []

    for s in students:
        s1, s2, ya = await student_year_average(db, s.id, year)
        incomplete = s1 is None or s2 is None
        if incomplete:
            projected = INCOMPLETE
        else:
            projected = PASSED if is_passed(ya, passing_mark) else FAILED

        class_id = await _student_class_in_year(db, s.id, source_academic_year_id) or s.current_class_id
        level = await _level(db, s.level_id)

        # projected target level for convenience
        if projected == PASSED:
            nxt = await _next_level(db, s.level_id)
            target_level_id = nxt.id if nxt else s.level_id
            target_level_name = nxt.name if nxt else (level.name if level else None)
        else:
            target_level_id = s.level_id
            target_level_name = level.name if level else None

        items.append(
            PreviewItem(
                student_id=s.id,
                student_code=s.student_code,
                full_name=s.full_name,
                class_id=class_id,
                class_name=await _class_name(db, class_id),
                level_id=s.level_id,
                level_name=level.name if level else None,
                s1_average=s1,
                s2_average=s2,
                year_average=ya,
                incomplete=incomplete,
                projected_result=projected,
                target_level_id=target_level_id,
                target_level_name=target_level_name,
            )
        )
    return year, items


# --------------------------------------------------------------------------
# apply
# --------------------------------------------------------------------------


async def apply_promotion(
    db: AsyncSession,
    source_academic_year_id: int,
    target_academic_year_id: int,
    overrides: list[ApplyOverride] | None = None,
    include_incomplete: bool = False,
) -> ApplyResult:
    source = await db.get(AcademicYear, source_academic_year_id)
    if source is None:
        raise AppError(404, "Source academic year not found", NOT_FOUND)
    target = await db.get(AcademicYear, target_academic_year_id)
    if target is None:
        raise AppError(404, "Target academic year not found", NOT_FOUND)
    if source.id == target.id:
        raise AppError(400, "Target academic year must differ from source", VALIDATION_ERROR)

    if await _already_promoted(db, source_academic_year_id):
        raise AppError(
            409,
            f"Promotion already applied for academic year '{source.label}'.",
            CONFLICT,
        )

    _, items = await promotion_preview(db, source_academic_year_id)
    overrides_map = {o.student_id: o.result for o in (overrides or [])}

    # 1. Determine result per student.
    @dataclass
    class Decision:
        student: Student
        result: str  # passed | failed
        s1: Decimal | None
        s2: Decimal | None
        ya: Decimal | None
        target_level_id: int | None

    decisions: list[Decision] = []
    skipped_incomplete = 0

    for item in items:
        student = await db.get(Student, item.student_id)
        if student is None:
            continue
        override = overrides_map.get(item.student_id)

        if override is not None:
            if override not in (PASSED, FAILED):
                raise AppError(400, f"Invalid override result '{override}'", VALIDATION_ERROR)
            result = override
        elif item.incomplete:
            if not include_incomplete:
                skipped_incomplete += 1
                continue
            # cannot compute -> treat as failed unless overridden
            result = FAILED
        else:
            result = item.projected_result

        if result == PASSED:
            nxt = await _next_level(db, student.level_id)
            target_level_id = nxt.id if nxt else student.level_id
        else:
            target_level_id = student.level_id

        decisions.append(
            Decision(
                student=student,
                result=result,
                s1=item.s1_average,
                s2=item.s2_average,
                ya=item.year_average,
                target_level_id=target_level_id,
            )
        )

    # 2. Assign classes per target level using Rule A within the target year.
    #    Group decisions by target level; preserve name order.
    decisions_by_level: dict[int | None, list[Decision]] = {}
    for d in decisions:
        decisions_by_level.setdefault(d.target_level_id, []).append(d)

    # occupancy in target year, starting from already-enrolled (non-participant) students
    assignments: dict[int, int | None] = {}

    # students participating in this promotion shouldn't count as pre-occupants
    participant_ids = {d.student.id for d in decisions}

    for target_level_id, group in decisions_by_level.items():
        if target_level_id is None:
            for d in group:
                assignments[d.student.id] = None
            continue

        classes = await _classes_for_level(db, target_level_id, target.id, source.id)
        class_ids = [c.id for c in classes]

        # current occupancy excluding participants being (re)assigned
        rows = await db.execute(
            select(Enrollment.class_id, Enrollment.student_id).where(
                Enrollment.academic_year_id == target.id,
                Enrollment.class_id.in_(class_ids) if class_ids else Enrollment.class_id.in_([-1]),
            )
        )
        occupied: dict[int, int] = {}
        for cid, sid in rows.all():
            if sid in participant_ids:
                continue
            occupied[cid] = occupied.get(cid, 0) + 1

        ordered = sort_students_by_name([d.student for d in group])
        mapping = assign_alphabetically(ordered, classes, occupied)
        assignments.update(mapping)

    # 3. Apply changes.
    promoted = 0
    repeated = 0
    now = datetime.now(timezone.utc)

    for d in decisions:
        student = d.student
        class_id = assignments.get(student.id)

        # source-year enrollment result
        src_enroll = (
            await db.execute(
                select(Enrollment).where(
                    Enrollment.student_id == student.id,
                    Enrollment.academic_year_id == source.id,
                )
            )
        ).scalars().first()
        if src_enroll is not None:
            src_enroll.result = EnrollmentResult.passed if d.result == PASSED else EnrollmentResult.failed

        # new target-year enrollment (preserve history; never delete source)
        existing_target = (
            await db.execute(
                select(Enrollment).where(
                    Enrollment.student_id == student.id,
                    Enrollment.academic_year_id == target.id,
                )
            )
        ).scalars().first()
        if class_id is not None:
            if existing_target is not None:
                existing_target.class_id = class_id
            else:
                db.add(
                    Enrollment(
                        student_id=student.id,
                        class_id=class_id,
                        academic_year_id=target.id,
                        result=EnrollmentResult.pending,
                    )
                )

        # move student
        student.level_id = d.target_level_id
        student.current_class_id = class_id
        student.academic_year_id = target.id

        # YearResult for source year
        db.add(
            YearResult(
                student_id=student.id,
                academic_year_id=source.id,
                s1_average=d.s1,
                s2_average=d.s2,
                year_average=d.ya if d.ya is not None else Decimal("0"),
                status=YearResultStatus.passed if d.result == PASSED else YearResultStatus.failed,
                decided_at=now,
            )
        )

        if d.result == PASSED:
            promoted += 1
        else:
            repeated += 1

    await db.flush()
    return ApplyResult(
        source_academic_year_id=source.id,
        target_academic_year_id=target.id,
        promoted=promoted,
        repeated=repeated,
        skipped_incomplete=skipped_incomplete,
        assignments=assignments,
    )


async def _classes_for_level(
    db: AsyncSession, level_id: int, target_year_id: int, source_year_id: int
) -> list[SchoolClass]:
    """Classes of a level, preferring target-year classes, then source-year, then any."""
    async def fetch(year_filter: int | None) -> list[SchoolClass]:
        stmt = select(SchoolClass).where(SchoolClass.level_id == level_id)
        if year_filter is not None:
            stmt = stmt.where(SchoolClass.academic_year_id == year_filter)
        stmt = stmt.order_by(SchoolClass.name.asc())
        return list((await db.execute(stmt)).scalars().all())

    in_target = await fetch(target_year_id)
    if in_target:
        return in_target
    in_source = await fetch(source_year_id)
    if in_source:
        return in_source
    return await fetch(None)
