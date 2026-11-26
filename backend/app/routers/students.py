"""Students router — admin CRUD + soft removal + class assignment + own results."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user, require_admin, require_student
from app.core.errors import CONFLICT, NOT_FOUND, AppError
from app.core.security import hash_password
from app.models.academic_year import AcademicYear
from app.models.enrollment import Enrollment
from app.models.enums import Semester, UserRole, UserStatus
from app.models.grade import Grade
from app.models.level import Level
from app.models.school_class import SchoolClass
from app.models.student import Student
from app.models.user import User
from app.models.year_result import YearResult
from app.schemas.common import Page, paginate
from app.schemas.student import (
    StudentClassAssignment,
    StudentCreate,
    StudentDetail,
    StudentOut,
    StudentUpdate,
)
from app.services.codes import generate_student_code
from app.services.grades_service import is_passed, semester_average, year_average
from app.services.results_service import current_academic_year, subject_coefficients

router = APIRouter(prefix="/students", tags=["students"])


async def _student_detail(db: AsyncSession, s: Student) -> StudentDetail:
    user = await db.get(User, s.user_id)
    level = await db.get(Level, s.level_id) if s.level_id else None
    cls = await db.get(SchoolClass, s.current_class_id) if s.current_class_id else None
    year = await db.get(AcademicYear, s.academic_year_id) if s.academic_year_id else None
    return StudentDetail(
        id=s.id,
        user_id=s.user_id,
        student_code=s.student_code,
        full_name=s.full_name,
        age=s.age,
        phone=s.phone,
        level_id=s.level_id,
        current_class_id=s.current_class_id,
        academic_year_id=s.academic_year_id,
        email=user.email if user else "",
        status=user.status if user else UserStatus.pending,
        level_name=level.name if level else None,
        class_name=cls.name if cls else None,
        academic_year_label=year.label if year else None,
    )


@router.get("", response_model=Page[StudentOut])
async def list_students(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(None),
    level_id: int | None = Query(None),
    class_id: int | None = Query(None),
    status: UserStatus | None = Query(None),
    academic_year_id: int | None = Query(None),
) -> Page[StudentOut]:
    stmt = select(Student).join(User, Student.user_id == User.id)
    if search:
        like = f"%{search.lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Student.full_name).like(like),
                func.lower(Student.student_code).like(like),
                func.lower(User.email).like(like),
            )
        )
    if level_id is not None:
        stmt = stmt.where(Student.level_id == level_id)
    if class_id is not None:
        stmt = stmt.where(Student.current_class_id == class_id)
    if status is not None:
        stmt = stmt.where(User.status == status)
    if academic_year_id is not None:
        stmt = stmt.where(Student.academic_year_id == academic_year_id)

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    stmt = stmt.order_by(Student.full_name.asc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).scalars().all()
    items = [StudentOut.model_validate(s) for s in rows]
    return paginate(items, total, page, page_size)


@router.get("/me", response_model=StudentDetail)
async def my_profile(user: User = Depends(require_student), db: AsyncSession = Depends(get_db)) -> StudentDetail:
    s = (await db.execute(select(Student).where(Student.user_id == user.id))).scalars().first()
    if s is None:
        raise AppError(404, "Student profile not found", NOT_FOUND)
    return await _student_detail(db, s)


@router.get("/me/results", response_model=dict)
async def my_results(user: User = Depends(require_student), db: AsyncSession = Depends(get_db)) -> dict:
    s = (await db.execute(select(Student).where(Student.user_id == user.id))).scalars().first()
    if s is None:
        raise AppError(404, "Student profile not found", NOT_FOUND)
    return await _results_payload(db, s)


@router.get("/me/year-result", response_model=dict | None)
async def my_year_result(user: User = Depends(require_student), db: AsyncSession = Depends(get_db)) -> dict | None:
    s = (await db.execute(select(Student).where(Student.user_id == user.id))).scalars().first()
    if s is None:
        raise AppError(404, "Student profile not found", NOT_FOUND)
    result = await db.execute(
        select(YearResult).where(YearResult.student_id == s.id).order_by(YearResult.decided_at.desc())
    )
    yr = result.scalars().first()
    if yr is None:
        return None
    return {
        "id": yr.id,
        "academic_year_id": yr.academic_year_id,
        "s1_average": yr.s1_average,
        "s2_average": yr.s2_average,
        "year_average": yr.year_average,
        "status": yr.status.value,
        "decided_at": yr.decided_at.isoformat(),
        "class_name": (await db.get(SchoolClass, s.current_class_id)).name if s.current_class_id else None,
        "level_name": (await db.get(Level, s.level_id)).name if s.level_id else None,
    }


@router.get("/me/feedback", response_model=list[dict])
async def my_feedback(user: User = Depends(require_student), db: AsyncSession = Depends(get_db)) -> list[dict]:
    from app.models.feedback import Feedback

    s = (await db.execute(select(Student).where(Student.user_id == user.id))).scalars().first()
    if s is None:
        raise AppError(404, "Student profile not found", NOT_FOUND)
    rows = (
        await db.execute(select(Feedback).where(Feedback.student_id == s.id).order_by(Feedback.created_at.desc()))
    ).scalars().all()
    return [
        {"id": f.id, "teacher_id": f.teacher_id, "text": f.text, "created_at": f.created_at.isoformat()}
        for f in rows
    ]


@router.get("/{student_id}", response_model=StudentDetail)
async def get_student(student_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> StudentDetail:
    s = await db.get(Student, student_id)
    if s is None:
        raise AppError(404, "Student not found", NOT_FOUND)
    return await _student_detail(db, s)


@router.post("", response_model=StudentDetail, status_code=201)
async def create_student(payload: StudentCreate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> StudentDetail:
    email = payload.email.lower().strip()
    clash = await db.execute(select(User).where(func.lower(User.email) == email))
    if clash.scalars().first() is not None:
        raise AppError(409, "A user with this email already exists.", CONFLICT)

    year_id = payload.academic_year_id
    if year_id is None:
        year = await current_academic_year(db)
        year_id = year.id if year else None

    user = User(
        role=UserRole.student,
        email=email,
        password_hash=hash_password(payload.password) if payload.password else None,
        status=payload.status,
    )
    db.add(user)
    await db.flush()
    student_code = await generate_student_code(db)
    s = Student(
        user_id=user.id,
        student_code=student_code,
        full_name=payload.full_name,
        age=payload.age,
        phone=payload.phone,
        level_id=payload.level_id,
        current_class_id=payload.current_class_id,
        academic_year_id=year_id,
    )
    db.add(s)
    await db.flush()
    if payload.current_class_id is not None and year_id is not None:
        db.add(Enrollment(student_id=s.id, class_id=payload.current_class_id, academic_year_id=year_id))
    await db.commit()
    await db.refresh(s)
    return await _student_detail(db, s)


@router.patch("/{student_id}", response_model=StudentDetail)
async def update_student(student_id: int, payload: StudentUpdate, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> StudentDetail:
    s = await db.get(Student, student_id)
    if s is None:
        raise AppError(404, "Student not found", NOT_FOUND)
    user = await db.get(User, s.user_id)

    data = payload.model_dump(exclude_unset=True)
    if "email" in data and data["email"] is not None:
        email = str(data["email"]).lower().strip()
        clash = await db.execute(select(User).where(func.lower(User.email) == email, User.id != s.user_id))
        if clash.scalars().first() is not None:
            raise AppError(409, "A user with this email already exists.", CONFLICT)
        if user:
            user.email = email
        data.pop("email")
    if "status" in data and data["status"] is not None:
        if user:
            user.status = data["status"]
        data.pop("status")

    for field, value in data.items():
        setattr(s, field, value)

    # keep enrollment in sync when class/year change manually
    if ("current_class_id" in data or "academic_year_id" in data) and s.current_class_id is not None and s.academic_year_id is not None:
        existing = (
            await db.execute(
                select(Enrollment).where(Enrollment.student_id == s.id, Enrollment.academic_year_id == s.academic_year_id)
            )
        ).scalars().first()
        if existing is not None:
            existing.class_id = s.current_class_id
        else:
            db.add(Enrollment(student_id=s.id, class_id=s.current_class_id, academic_year_id=s.academic_year_id))

    await db.commit()
    await db.refresh(s)
    return await _student_detail(db, s)


@router.post("/{student_id}/assign-class", response_model=StudentDetail)
async def assign_class(student_id: int, payload: StudentClassAssignment, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> StudentDetail:
    s = await db.get(Student, student_id)
    if s is None:
        raise AppError(404, "Student not found", NOT_FOUND)
    s.current_class_id = payload.current_class_id
    if payload.current_class_id is not None:
        cls = await db.get(SchoolClass, payload.current_class_id)
        if cls is None:
            raise AppError(404, "Class not found", NOT_FOUND)
        # set level consistent with class
        s.level_id = cls.level_id
        year_id = s.academic_year_id or cls.academic_year_id
        if s.academic_year_id is None:
            s.academic_year_id = cls.academic_year_id
        existing = (
            await db.execute(
                select(Enrollment).where(Enrollment.student_id == s.id, Enrollment.academic_year_id == year_id)
            )
        ).scalars().first()
        if existing is not None:
            existing.class_id = payload.current_class_id
        else:
            db.add(Enrollment(student_id=s.id, class_id=payload.current_class_id, academic_year_id=year_id))
    await db.commit()
    await db.refresh(s)
    return await _student_detail(db, s)


@router.delete("/{student_id}", response_model=dict)
async def remove_student(student_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    """Soft remove: status -> disabled. Historical data preserved."""
    s = await db.get(Student, student_id)
    if s is None:
        raise AppError(404, "Student not found", NOT_FOUND)
    user = await db.get(User, s.user_id)
    if user:
        user.status = UserStatus.disabled
    await db.commit()
    return {"message": "Student disabled", "id": student_id}


@router.get("/{student_id}/results", response_model=dict)
async def student_results(student_id: int, db: AsyncSession = Depends(get_db), _: User = Depends(get_current_user)) -> dict:
    s = await db.get(Student, student_id)
    if s is None:
        raise AppError(404, "Student not found", NOT_FOUND)
    return await _results_payload(db, s)


async def _results_payload(db: AsyncSession, s: Student) -> dict:
    """Grades per semester/subject + averages + pass/fail projection."""
    year = await db.get(AcademicYear, s.academic_year_id) if s.academic_year_id else await current_academic_year(db)
    coefs = await subject_coefficients(db)

    # gather subjects map
    from app.models.subject import Subject

    subjects = {sid: name for sid, name in (await db.execute(select(Subject.id, Subject.name))).all()}

    if year is None:
        return {"subjects": [], "s1_average": None, "s2_average": None, "year_average": None, "projection": None, "incomplete": True}

    stmt = (
        select(Grade)
        .join(SchoolClass, Grade.class_id == SchoolClass.id)
        .where(Grade.student_id == s.id)
        .where(SchoolClass.academic_year_id == year.id)
    )
    grades = list((await db.execute(stmt)).scalars().all())

    s1_grades = [g for g in grades if g.semester == Semester.S1]
    s2_grades = [g for g in grades if g.semester == Semester.S2]
    s1_avg = semester_average(s1_grades, coefs)
    s2_avg = semester_average(s2_grades, coefs)
    w1 = year.weight_s1
    w2 = year.weight_s2
    ya = year_average(s1_avg, s2_avg, w1, w2)
    incomplete = s1_avg is None or s2_avg is None
    projection = None
    if not incomplete:
        projection = "passed" if is_passed(ya, year.passing_mark) else "failed"

    # per-subject breakdown
    subject_ids = sorted({g.subject_id for g in grades})
    subjects_payload = []
    for sid in subject_ids:
        sg = [g for g in grades if g.subject_id == sid]
        s1g = [g for g in sg if g.semester == Semester.S1]
        s2g = [g for g in sg if g.semester == Semester.S2]
        subjects_payload.append(
            {
                "subject_id": sid,
                "subject_name": subjects.get(sid, ""),
                "coefficient": str(coefs.get(sid, 1)),
                "s1": [{"score": str(g.score), "comment": g.comment} for g in s1g],
                "s2": [{"score": str(g.score), "comment": g.comment} for g in s2g],
                "s1_average": semester_average(s1g, coefs),
                "s2_average": semester_average(s2g, coefs),
            }
        )

    return {
        "academic_year_id": year.id,
        "subjects": subjects_payload,
        "s1_average": s1_avg,
        "s2_average": s2_avg,
        "year_average": ya,
        "weight_s1": str(w1),
        "weight_s2": str(w2),
        "passing_mark": str(year.passing_mark),
        "incomplete": incomplete,
        # projection only shown once both semesters have data
        "projection": projection,
    }

