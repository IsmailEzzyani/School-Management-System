"""API-level promotion test incl. alphabetical distribution + weight changes."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.core.security import hash_password
from app.models.academic_year import AcademicYear
from app.models.admin import Admin
from app.models.enums import Semester, UserRole, UserStatus
from app.models.enrollment import Enrollment
from app.models.grade import Grade
from app.models.level import Level
from app.models.school_class import SchoolClass
from app.models.student import Student
from app.models.subject import Subject
from app.models.teacher import Teacher
from app.models.user import User

API = "/api/v1"


async def _setup(db, weight_s1=Decimal("0.4"), weight_s2=Decimal("0.6"), passing=Decimal("10.0")):
    au = User(role=UserRole.admin, email="admin@x.com", password_hash=hash_password("adminpass"), status=UserStatus.active)
    db.add(au); await db.flush(); db.add(Admin(user_id=au.id, full_name="Admin"))
    l1 = Level(name="Year 1"); l2 = Level(name="Year 2"); db.add_all([l1, l2]); await db.flush()
    src = AcademicYear(label="2025-2026", start_date=date(2025,9,1), end_date=date(2026,6,30), is_current=True, weight_s1=weight_s1, weight_s2=weight_s2, passing_mark=passing)
    tgt = AcademicYear(label="2026-2027", start_date=date(2026,9,1), end_date=date(2027,6,30), is_current=False)
    db.add_all([src, tgt]); await db.flush()
    subj = Subject(name="Math", coefficient=Decimal("1")); db.add(subj); await db.flush()
    c_src = SchoolClass(name="1-A", level_id=l1.id, capacity=30, academic_year_id=src.id); db.add(c_src); await db.flush()
    c_tgt = SchoolClass(name="2-A", level_id=l2.id, capacity=1, academic_year_id=tgt.id); db.add(c_tgt); await db.flush()
    c_tgt2 = SchoolClass(name="2-B", level_id=l2.id, capacity=1, academic_year_id=tgt.id); db.add(c_tgt2); await db.flush()
    tu = User(role=UserRole.teacher, email="t@x.com", password_hash="x", status=UserStatus.active); db.add(tu); await db.flush()
    teacher = Teacher(user_id=tu.id, teacher_code="TCH-0001", full_name="T", phone="1"); db.add(teacher); await db.flush()
    await db.commit()
    return au, l1, l2, src, tgt, subj, c_src, c_tgt, c_tgt2, teacher


async def _add_student(db, name, level_id, class_id, year_id, s1, s2, subj, teacher):
    u = User(role=UserRole.student, email=name.replace(" ", "").lower() + "@x.com", password_hash="x", status=UserStatus.active)
    db.add(u); await db.flush()
    s = Student(user_id=u.id, student_code="STU-" + name.replace(" ", ""), full_name=name, age=10, phone="1", level_id=level_id, current_class_id=class_id, academic_year_id=year_id)
    db.add(s); await db.flush(); db.add(Enrollment(student_id=s.id, class_id=class_id, academic_year_id=year_id)); await db.flush()
    db.add_all([
        Grade(student_id=s.id, subject_id=subj.id, class_id=class_id, teacher_id=teacher.id, semester=Semester.S1, score=Decimal(str(s1))),
        Grade(student_id=s.id, subject_id=subj.id, class_id=class_id, teacher_id=teacher.id, semester=Semester.S2, score=Decimal(str(s2))),
    ])
    await db.commit()
    return s


async def test_promotion_api_alphabetical_and_weights(client, db_session):
    au, l1, l2, src, tgt, subj, c_src, c_tgt, c_tgt2, teacher = await _setup(db_session)
    # names to test surname-first; both passed
    await _add_student(db_session, "Zed Adams", l1.id, c_src.id, src.id, 14, 14, subj, teacher)
    await _add_student(db_session, "Amy Brown", l1.id, c_src.id, src.id, 16, 16, subj, teacher)

    login = await client.post(f"{API}/auth/login", json={"identifier": "admin@x.com", "password": "adminpass"})
    h = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # preview
    prev = await client.get(f"{API}/admin/promotion/preview", params={"academic_year_id": src.id}, headers=h)
    assert prev.status_code == 200, prev.text
    items = prev.json()["items"]
    assert len(items) == 2 and all(i["projected_result"] == "passed" for i in items)

    # apply
    apply = await client.post(f"{API}/admin/promotion/apply", json={"academic_year_id": src.id, "target_academic_year_id": tgt.id}, headers=h)
    assert apply.status_code == 200, apply.text
    body = apply.json()
    assert body["promoted"] == 2

    # alphabetical: Amy Brown (surname Brown) before Zed Adams (surname Adams)?
    # surname Adams < Brown, so Zed Adams first! -> 2-A gets Zed, 2-B gets Amy
    # capacity 1 each
    from sqlalchemy import select
    from app.models.student import Student as S
    rows = (await db_session.execute(select(S))).scalars().all()
    cls_by_name = {}
    for r in rows:
        c = await db_session.get(SchoolClass, r.current_class_id)
        cls_by_name[r.full_name] = c.name if c else None
    # surname-first: Adams(Zed) < Brown(Amy)
    assert cls_by_name["Zed Adams"] == "2-A"
    assert cls_by_name["Amy Brown"] == "2-B"

    # second apply blocked
    again = await client.post(f"{API}/admin/promotion/apply", json={"academic_year_id": src.id, "target_academic_year_id": tgt.id}, headers=h)
    assert again.status_code == 409


async def test_changing_weights_changes_year_average_and_results(client, db_session):
    au, l1, l2, src, tgt, subj, c_src, c_tgt, c_tgt2, teacher = await _setup(db_session, weight_s1=Decimal("0.4"), weight_s2=Decimal("0.6"), passing=Decimal("10.0"))
    # student s1=8 s2=12
    s = await _add_student(db_session, "Weight Kid", l1.id, c_src.id, src.id, 8, 12, subj, teacher)
    # student token
    login_s = await client.post(f"{API}/auth/login", json={"identifier": "weightkid@x.com", "password": "x"})
    # student password is "x" -> login; but auth requires min len? login doesn't check length. ok
    sh = {"Authorization": f"Bearer {login_s.json().get('access_token')}"} if login_s.status_code == 200 else None

    alogin = await client.post(f"{API}/auth/login", json={"identifier": "admin@x.com", "password": "adminpass"})
    h = {"Authorization": f"Bearer {alogin.json()['access_token']}"}

    # current weights 0.4/0.6 -> year avg = 8*.4+12*.6 = 3.2+7.2 = 10.4 passed
    prev1 = await client.get(f"{API}/admin/promotion/preview", params={"academic_year_id": src.id}, headers=h)
    it1 = prev1.json()["items"][0]
    assert it1["year_average"] == "10.40" and it1["projected_result"] == "passed"

    # change weights to 0.6/0.4 -> 8*.6+12*.4 = 4.8+4.8=9.6 failed
    upd = await client.patch(f"{API}/academic-years/{src.id}", json={"weight_s1": "0.6", "weight_s2": "0.4"}, headers=h)
    assert upd.status_code == 200, upd.text

    prev2 = await client.get(f"{API}/admin/promotion/preview", params={"academic_year_id": src.id}, headers=h)
    it2 = prev2.json()["items"][0]
    assert it2["year_average"] == "9.60" and it2["projected_result"] == "failed"

    # weights must sum to 1
    bad = await client.patch(f"{API}/academic-years/{src.id}", json={"weight_s1": "0.6", "weight_s2": "0.6"}, headers=h)
    assert bad.status_code == 400
