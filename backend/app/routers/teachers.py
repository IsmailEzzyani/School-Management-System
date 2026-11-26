"""Teachers router — admin CRUD + teacher assignments + self profile."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user, require_admin, require_teacher
from app.core.errors import CONFLICT, NOT_FOUND, AppError
from app.core.security import generate_temp_password, hash_password
from app.models.enums import UserRole, UserStatus
from app.models.teacher import Teacher
from app.models.teacher_assignment import TeacherAssignment
from app.models.user import User
from app.schemas.common import Page, paginate
from app.schemas.teacher import (
    TeacherAssignmentCreate,
    TeacherAssignmentOut,
    TeacherCreate,
    TeacherCreateResponse,
    TeacherDetail,
    TeacherOut,
    TeacherUpdate,
)
from app.services.codes import generate_teacher_code

router = APIRouter(prefix="/teachers", tags=["teachers"])


async def _teacher_detail(db: AsyncSession, t: Teacher) -> TeacherDetail:
    user = await db.get(User, t.user_id)
    return TeacherDetail(
        id=t.id,
        user_id=t.user_id,
        teacher_code=t.teacher_code,
        full_name=t.full_name,
        phone=t.phone,
        email=user.email if user else "",
        status=user.status if user else UserStatus.active,
    )


@router.get("", response_model=Page[TeacherOut])
async def list_teachers(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(None),
) -> Page[TeacherOut]:
    stmt = select(Teacher)
    if search:
        like = f"%{search.lower()}%"
        stmt = stmt.where(func.lower(Teacher.full_name).like(like) | func.lower(Teacher.teacher_code).like(like))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    stmt = stmt.order_by(Teacher.full_name.asc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).scalars().all()
    return paginate([TeacherOut.model_validate(t) for t in rows], total, page, page_size)


@router.get("/me", response_model=TeacherDetail)
async def my_profile(user: User = Depends(require_teacher), db: AsyncSession = Depends(get_db)) -> TeacherDetail:
    t = (await db.execute(select(Teacher).where(Teacher.user_id == user.id))).scalars().first()
    if t is None:
        raise AppError(404, "Teacher profile not found", NOT_FOUND)
    return await _teacher_detail(db, t)


@router.get("/{teacher_id}", response_model=TeacherDetail)
async def get_teacher(teacher_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> TeacherDetail:
    t = await db.get(Teacher, teacher_id)
    if t is None:
        raise AppError(404, "Teacher not found", NOT_FOUND)
    return await _teacher_detail(db, t)


@router.post("", response_model=TeacherCreateResponse, status_code=201)
async def create_teacher(payload: TeacherCreate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> TeacherCreateResponse:
    email = payload.email.lower().strip()
    clash = await db.execute(select(User).where(func.lower(User.email) == email))
    if clash.scalars().first() is not None:
        raise AppError(409, "A user with this email already exists.", CONFLICT)

    temp_password = payload.temp_password or generate_temp_password()
    user = User(
        role=UserRole.teacher,
        email=email,
        password_hash=hash_password(temp_password),
        status=UserStatus.active,
        must_change_password=True,  # change on first login
    )
    db.add(user)
    await db.flush()
    teacher_code = await generate_teacher_code(db)
    t = Teacher(user_id=user.id, teacher_code=teacher_code, full_name=payload.full_name, phone=payload.phone)
    db.add(t)
    await db.commit()
    await db.refresh(t)
    detail = await _teacher_detail(db, t)
    return TeacherCreateResponse(**detail.model_dump(), temp_password=temp_password)


@router.patch("/{teacher_id}", response_model=TeacherDetail)
async def update_teacher(teacher_id: int, payload: TeacherUpdate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> TeacherDetail:
    t = await db.get(Teacher, teacher_id)
    if t is None:
        raise AppError(404, "Teacher not found", NOT_FOUND)
    user = await db.get(User, t.user_id)
    data = payload.model_dump(exclude_unset=True)
    if "email" in data and data["email"] is not None:
        email = str(data["email"]).lower().strip()
        clash = await db.execute(select(User).where(func.lower(User.email) == email, User.id != t.user_id))
        if clash.scalars().first() is not None:
            raise AppError(409, "A user with this email already exists.", CONFLICT)
        if user:
            user.email = email
        data.pop("email")
    if "status" in data and data["status"] is not None:
        if user:
            user.status = data["status"]
        data.pop("status")
    if "full_name" in data and data["full_name"] is not None:
        t.full_name = data["full_name"]
        data.pop("full_name")
    if "phone" in data:
        t.phone = data["phone"]
        data.pop("phone")
    for field, value in data.items():
        setattr(t, field, value)
    await db.commit()
    await db.refresh(t)
    return await _teacher_detail(db, t)


@router.delete("/{teacher_id}", response_model=dict)
async def remove_teacher(teacher_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    t = await db.get(Teacher, teacher_id)
    if t is None:
        raise AppError(404, "Teacher not found", NOT_FOUND)
    user = await db.get(User, t.user_id)
    if user:
        user.status = UserStatus.disabled
    await db.commit()
    return {"message": "Teacher disabled", "id": teacher_id}


# --------------------------------------------------------------------------
# Teacher assignments
# --------------------------------------------------------------------------


@router.get("/{teacher_id}/assignments", response_model=list[TeacherAssignmentOut])
async def list_assignments(teacher_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> list[TeacherAssignmentOut]:
    rows = (await db.execute(select(TeacherAssignment).where(TeacherAssignment.teacher_id == teacher_id))).scalars().all()
    return [TeacherAssignmentOut.model_validate(a) for a in rows]


@router.post("/assignments", response_model=TeacherAssignmentOut, status_code=201)
async def create_assignment(payload: TeacherAssignmentCreate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> TeacherAssignmentOut:
    clash = await db.execute(
        select(TeacherAssignment).where(
            TeacherAssignment.teacher_id == payload.teacher_id,
            TeacherAssignment.class_id == payload.class_id,
            TeacherAssignment.subject_id == payload.subject_id,
        )
    )
    if clash.scalars().first() is not None:
        raise AppError(409, "Assignment already exists", CONFLICT)
    a = TeacherAssignment(teacher_id=payload.teacher_id, class_id=payload.class_id, subject_id=payload.subject_id)
    db.add(a)
    await db.commit()
    await db.refresh(a)
    return TeacherAssignmentOut.model_validate(a)


@router.delete("/assignments/{assignment_id}", response_model=dict)
async def delete_assignment(assignment_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    a = await db.get(TeacherAssignment, assignment_id)
    if a is None:
        raise AppError(404, "Assignment not found", NOT_FOUND)
    await db.delete(a)
    await db.commit()
    return {"message": "Assignment deleted", "id": assignment_id}
