"""Classes router — CRUD, roster, Rule-A alphabetical assignment."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user, require_admin
from app.core.errors import NOT_FOUND, VALIDATION_ERROR, AppError
from app.models.enrollment import Enrollment
from app.models.enums import UserStatus
from app.models.school_class import SchoolClass
from app.models.student import Student
from app.models.user import User
from app.schemas.school_class import ClassAssignStudents, ClassCreate, ClassOut, ClassUpdate
from app.services.assignment_service import assign_alphabetically
from app.services.results_service import current_academic_year

router = APIRouter(prefix="/classes", tags=["classes"])


@router.get("", response_model=list[ClassOut])
async def list_classes(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
    level_id: int | None = Query(None),
    academic_year_id: int | None = Query(None),
) -> list[ClassOut]:
    stmt = select(SchoolClass)
    if level_id is not None:
        stmt = stmt.where(SchoolClass.level_id == level_id)
    if academic_year_id is not None:
        stmt = stmt.where(SchoolClass.academic_year_id == academic_year_id)
    stmt = stmt.order_by(SchoolClass.name.asc())
    result = await db.execute(stmt)
    return [ClassOut.model_validate(x) for x in result.scalars().all()]


@router.get("/{class_id}", response_model=ClassOut)
async def get_class(class_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> ClassOut:
    cls = await db.get(SchoolClass, class_id)
    if cls is None:
        raise AppError(404, "Class not found", NOT_FOUND)
    return ClassOut.model_validate(cls)


@router.post("", response_model=ClassOut, status_code=201)
async def create_class(payload: ClassCreate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> ClassOut:
    cls = SchoolClass(
        name=payload.name,
        level_id=payload.level_id,
        capacity=payload.capacity,
        academic_year_id=payload.academic_year_id,
    )
    db.add(cls)
    await db.commit()
    await db.refresh(cls)
    return ClassOut.model_validate(cls)


@router.patch("/{class_id}", response_model=ClassOut)
async def update_class(class_id: int, payload: ClassUpdate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> ClassOut:
    cls = await db.get(SchoolClass, class_id)
    if cls is None:
        raise AppError(404, "Class not found", NOT_FOUND)
    if payload.name is not None:
        cls.name = payload.name
    if payload.level_id is not None:
        cls.level_id = payload.level_id
    if payload.capacity is not None:
        cls.capacity = payload.capacity
    if payload.academic_year_id is not None:
        cls.academic_year_id = payload.academic_year_id
    await db.commit()
    await db.refresh(cls)
    return ClassOut.model_validate(cls)


@router.delete("/{class_id}", response_model=dict)
async def delete_class(class_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    cls = await db.get(SchoolClass, class_id)
    if cls is None:
        raise AppError(404, "Class not found", NOT_FOUND)
    await db.delete(cls)
    await db.commit()
    return {"message": "Class deleted", "id": class_id}


@router.get("/{class_id}/roster", response_model=list[dict])
async def class_roster(class_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> list[dict]:
    cls = await db.get(SchoolClass, class_id)
    if cls is None:
        raise AppError(404, "Class not found", NOT_FOUND)
    # roster = enrolled in this class for this year OR currently assigned
    enrolled_ids = (
        await db.execute(select(Enrollment.student_id).where(Enrollment.class_id == class_id))
    ).scalars().all()
    current_ids = (await db.execute(select(Student.id).where(Student.current_class_id == class_id))).scalars().all()
    ids = sorted(set(enrolled_ids) | set(current_ids))
    if not ids:
        return []
    rows = (
        await db.execute(
            select(Student)
            .join(User, Student.user_id == User.id)
            .where(Student.id.in_(ids))
            .where(User.status == UserStatus.active)
            .order_by(Student.full_name.asc())
        )
    ).scalars().all()
    return [{"id": s.id, "student_code": s.student_code, "full_name": s.full_name} for s in rows]


@router.post("/assign", response_model=dict)
async def assign_students(payload: ClassAssignStudents, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    """Rule A — assign unassigned students of a level alphabetically by capacity."""
    level_id = payload.level_id

    year_id = payload.academic_year_id
    if year_id is None:
        year = await current_academic_year(db)
        year_id = year.id if year else None
    if year_id is None:
        raise AppError(400, "No current academic year; provide academic_year_id.", VALIDATION_ERROR)

    classes = list(
        (
            await db.execute(
                select(SchoolClass)
                .where(SchoolClass.level_id == level_id)
                .where(SchoolClass.academic_year_id == year_id)
                .order_by(SchoolClass.name.asc())
            )
        ).scalars().all()
    )
    if not classes:
        raise AppError(400, "No classes exist for this level in the academic year.", VALIDATION_ERROR)
    class_ids = [c.id for c in classes]

    if payload.student_ids is not None:
        candidate_ids = payload.student_ids
    else:
        # unassigned active students at this level
        candidate_ids = list(
            (
                await db.execute(
                    select(Student.id)
                    .join(User, Student.user_id == User.id)
                    .where(Student.level_id == level_id)
                    .where(Student.current_class_id.is_(None))
                    .where(User.status == UserStatus.active)
                )
            ).scalars().all()
        )

    if not candidate_ids:
        return {"assigned": 0, "assignments": {}}

    students = list(
        (await db.execute(select(Student).where(Student.id.in_(candidate_ids)))).scalars().all()
    )
    # only students at this level
    students = [s for s in students if s.level_id == level_id]

    # current occupancy in target classes (excluding students being re-assigned)
    candidate_set = {s.id for s in students}
    # count occupancy: query with student id
    occ_rows = (
        await db.execute(
            select(Student.current_class_id, Student.id).where(Student.current_class_id.in_(class_ids))
        )
    ).all()
    occupied: dict[int, int] = {}
    for cid, sid in occ_rows:
        if sid in candidate_set:
            continue
        occupied[cid] = occupied.get(cid, 0) + 1

    mapping = assign_alphabetically(students, classes, occupied)

    for s in students:
        new_class = mapping.get(s.id)
        if new_class is None:
            continue
        s.current_class_id = new_class
        existing = (
            await db.execute(
                select(Enrollment).where(Enrollment.student_id == s.id, Enrollment.academic_year_id == year_id)
            )
        ).scalars().first()
        if existing is not None:
            existing.class_id = new_class
        else:
            db.add(Enrollment(student_id=s.id, class_id=new_class, academic_year_id=year_id))
        s.academic_year_id = year_id

    await db.commit()
    return {
        "assigned": sum(1 for v in mapping.values() if v is not None),
        "assignments": {str(k): v for k, v in mapping.items()},
    }

