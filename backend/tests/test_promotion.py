"""Rule C — promotion pass/fail with configurable passing_mark + idempotency."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from app.core.errors import AppError
from app.models.academic_year import AcademicYear
from app.models.enums import EnrollmentResult, Semester, UserRole, UserStatus, YearResultStatus
from app.models.grade import Grade
from app.models.level import Level
from app.models.school_class import SchoolClass
from app.models.enrollment import Enrollment
from app.models.student import Student
from app.models.subject import Subject
from app.models.teacher import Teacher
from app.models.user import User
from app.services.promotion_service import apply_promotion, promotion_preview


async def _seed(db, passing_mark=Decimal("10.0"), weight_s1=Decimal("0.4"), weight_s2=Decimal("0.6")):
    l1 = Level(name="Year 1")
    l2 = Level(name="Year 2")
    db.add_all([l1, l2])
    await db.flush()

    src = AcademicYear(
        label="2025-2026", start_date=date(2025, 9, 1), end_date=date(2026, 6, 30),
        is_current=True, weight_s1=weight_s1, weight_s2=weight_s2, passing_mark=passing_mark,
    )
    tgt = AcademicYear(label="2026-2027", start_date=date(2026, 9, 1), end_date=date(2027, 6, 30), is_current=False)
    db.add_all([src, tgt])
    await db.flush()

    subj_math = Subject(name="Math", coefficient=Decimal("2"))
    subj_eng = Subject(name="English", coefficient=Decimal("1"))
    db.add_all([subj_math, subj_eng])
    await db.flush()

    # classes in target year
    c_src = SchoolClass(name="1-A", level_id=l1.id, capacity=30, academic_year_id=src.id)
    c_l1_tgt = SchoolClass(name="1-A", level_id=l1.id, capacity=1, academic_year_id=tgt.id)
    c_l2_a = SchoolClass(name="2-A", level_id=l2.id, capacity=1, academic_year_id=tgt.id)
    c_l2_b = SchoolClass(name="2-B", level_id=l2.id, capacity=1, academic_year_id=tgt.id)
    db.add_all([c_src, c_l1_tgt, c_l2_a, c_l2_b])
    await db.flush()

    # teacher
    tuser = User(role=UserRole.teacher, email="t@x.com", password_hash="x", status=UserStatus.active)
    db.add(tuser)
    await db.flush()
    teacher = Teacher(user_id=tuser.id, teacher_code="TCH-0001", full_name="Teach", phone="1")
    db.add(teacher)
    await db.flush()

    return l1, l2, src, tgt, subj_math, subj_eng, c_src, c_l1_tgt, c_l2_a, c_l2_b, teacher


async def _add_student(db, name, level_id, class_id, year_id, s1_math, s1_eng, s2_math, s2_eng, teacher, subj_math, subj_eng, class_id_for_grades=None):
    u = User(role=UserRole.student, email=f"{name.replace(' ', '').lower()}@x.com", password_hash="x", status=UserStatus.active)
    db.add(u)
    await db.flush()
    s = Student(user_id=u.id, student_code=f"STU-X-{name}", full_name=name, age=10, phone="1",
                level_id=level_id, current_class_id=class_id, academic_year_id=year_id)
    db.add(s)
    await db.flush()
    db.add(Enrollment(student_id=s.id, class_id=class_id, academic_year_id=year_id))
    gclass = class_id_for_grades or class_id
    def g(subj, sem, score):
        return Grade(student_id=s.id, subject_id=subj.id, class_id=gclass, teacher_id=teacher.id, semester=sem, score=Decimal(str(score)))
    db.add_all([
        g(subj_math, Semester.S1, s1_math), g(subj_eng, Semester.S1, s1_eng),
        g(subj_math, Semester.S2, s2_math), g(subj_eng, Semester.S2, s2_eng),
    ])
    await db.flush()
    return s


async def test_promotion_pass_fail_with_configurable_passing_mark(db_session):
    l1, l2, src, tgt, m, e, c_src, c1, c2a, c2b, teacher = await _seed(db_session, passing_mark=Decimal("12.0"))
    # student A: s1=10 s2=10 -> year=10 <12 failed; s1=14 s2=14 -> 14 passed
    await _add_student(db_session, "Zed Adams", l1.id, c_src.id, src.id, 10, 10, 10, 10, teacher, m, e, c_src.id)
    await _add_student(db_session, "Amy Brown", l1.id, c_src.id, src.id, 14, 14, 14, 14, teacher, m, e, c_src.id)
    await db_session.commit()

    _, items = await promotion_preview(db_session, src.id)
    proj = {i.full_name: i.projected_result for i in items}
    assert proj["Amy Brown"] == "passed"
    assert proj["Zed Adams"] == "failed"

    res = await apply_promotion(db_session, src.id, tgt.id)
    assert res.promoted == 1
    assert res.repeated == 1

    # check student outcomes
    from sqlalchemy import select
    rows = (await db_session.execute(select(Student))).scalars().all()
    by_name = {s.full_name: s for s in rows}
    # Amy passed -> next level
    assert by_name["Amy Brown"].level_id == l2.id
    # Zed failed -> same level
    assert by_name["Zed Adams"].level_id == l1.id
    # both moved to target year
    assert by_name["Amy Brown"].academic_year_id == tgt.id
    assert by_name["Zed Adams"].academic_year_id == tgt.id

    # YearResult rows created
    from app.models.year_result import YearResult
    yrs = (await db_session.execute(select(YearResult))).scalars().all()
    assert len(yrs) == 2
    statuses = sorted(yr.status for yr in yrs)
    assert statuses == sorted([YearResultStatus.passed, YearResultStatus.failed])

    # source enrollment result set
    src_enrolls = (await db_session.execute(select(Enrollment).where(Enrollment.academic_year_id == src.id))).scalars().all()
    results = {en.result for en in src_enrolls}
    assert EnrollmentResult.passed in results and EnrollmentResult.failed in results

    # history preserved: source class + grades remain
    assert (await db_session.get(SchoolClass, c_src.id)) is not None


async def test_promotion_changing_weights_changes_outcome(db_session):
    # s1=8 s2=12; weights 0.4/0.6 -> 8*.4+12*.6=4.8+7.2=12 ; weights 0.6/0.4 -> 4.8+4.8=9.6
    l1, l2, src, tgt, m, e, c_src, c1, c2a, c2b, teacher = await _seed(db_session, passing_mark=Decimal("10.0"), weight_s1=Decimal("0.6"), weight_s2=Decimal("0.4"))
    # need single-subject to control average: use math only grades
    u = User(role=UserRole.student, email="w@x.com", password_hash="x", status=UserStatus.active)
    db_session.add(u); await db_session.flush()
    s = Student(user_id=u.id, student_code="STU-W", full_name="Weight Test", age=10, phone="1", level_id=l1.id, current_class_id=c_src.id, academic_year_id=src.id)
    db_session.add(s); await db_session.flush()
    db_session.add(Enrollment(student_id=s.id, class_id=c_src.id, academic_year_id=src.id))
    db_session.add_all([
        Grade(student_id=s.id, subject_id=m.id, class_id=c_src.id, teacher_id=teacher.id, semester=Semester.S1, score=Decimal("8")),
        Grade(student_id=s.id, subject_id=m.id, class_id=c_src.id, teacher_id=teacher.id, semester=Semester.S2, score=Decimal("12")),
    ])
    await db_session.commit()

    _, items = await promotion_preview(db_session, src.id)
    item = next(i for i in items if i.student_id == s.id)
    # weight 0.6/0.4 -> 8*0.6 + 12*0.4 = 4.8 + 4.8 = 9.6 < 10 failed
    assert item.year_average == Decimal("9.60")
    assert item.projected_result == "failed"


async def test_promotion_idempotent(db_session):
    l1, l2, src, tgt, m, e, c_src, c1, c2a, c2b, teacher = await _seed(db_session)
    await _add_student(db_session, "Ann Lee", l1.id, c_src.id, src.id, 15, 15, 15, 15, teacher, m, e, c_src.id)
    await db_session.commit()

    await apply_promotion(db_session, src.id, tgt.id)
    await db_session.commit()
    with pytest.raises(AppError) as ei:
        await apply_promotion(db_session, src.id, tgt.id)
    assert ei.value.status_code == 409


async def test_incomplete_flagged_and_excluded(db_session):
    l1, l2, src, tgt, m, e, c_src, c1, c2a, c2b, teacher = await _seed(db_session)
    # student with only S1 grades -> incomplete
    u = User(role=UserRole.student, email="inc@x.com", password_hash="x", status=UserStatus.active)
    db_session.add(u); await db_session.flush()
    s = Student(user_id=u.id, student_code="STU-INC", full_name="Inc Omplete", age=10, phone="1", level_id=l1.id, current_class_id=c_src.id, academic_year_id=src.id)
    db_session.add(s); await db_session.flush()
    db_session.add(Enrollment(student_id=s.id, class_id=c_src.id, academic_year_id=src.id))
    db_session.add(Grade(student_id=s.id, subject_id=m.id, class_id=c_src.id, teacher_id=teacher.id, semester=Semester.S1, score=Decimal("18")))
    await db_session.commit()

    _, items = await promotion_preview(db_session, src.id)
    item = next(i for i in items if i.student_id == s.id)
    assert item.incomplete is True
    assert item.projected_result == "incomplete"
    assert item.year_average is None

    # excluded by default
    res = await apply_promotion(db_session, src.id, tgt.id)
    assert res.skipped_incomplete >= 1
    from sqlalchemy import select
    from app.models.year_result import YearResult
    yrs = (await db_session.execute(select(YearResult).where(YearResult.student_id == s.id))).scalars().all()
    assert len(yrs) == 0
