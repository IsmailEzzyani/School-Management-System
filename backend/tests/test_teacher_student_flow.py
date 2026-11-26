"""Teacher posts grade + homework → student sees both + notification."""

from __future__ import annotations

from datetime import date, timedelta

from app.core.security import hash_password
from app.models.academic_year import AcademicYear
from app.models.enums import UserRole, UserStatus
from app.models.school_class import SchoolClass
from app.models.student import Student
from app.models.subject import Subject
from app.models.teacher import Teacher
from app.models.teacher_assignment import TeacherAssignment
from app.models.user import User

API = "/api/v1"


async def test_teacher_grade_and_homework_student_notified(client, db_session):
    # academic year
    year = AcademicYear(label="2025-2026", start_date=date(2025, 9, 1), end_date=date(2026, 6, 30), is_current=True)
    db_session.add(year); await db_session.flush()
    subj = Subject(name="Math", coefficient=1); db_session.add(subj); await db_session.flush()

    # teacher
    tu = User(role=UserRole.teacher, email="t@x.com", password_hash=hash_password("password123"), status=UserStatus.active)
    db_session.add(tu); await db_session.flush()
    teacher = Teacher(user_id=tu.id, teacher_code="TCH-0001", full_name="Teacher", phone="1"); db_session.add(teacher); await db_session.flush()

    # class
    cls = SchoolClass(name="1-A", level_id=1, capacity=30, academic_year_id=year.id)
    db_session.add(cls); await db_session.flush()
    db_session.add(TeacherAssignment(teacher_id=teacher.id, class_id=cls.id, subject_id=subj.id))

    # student in class
    su = User(role=UserRole.student, email="s@x.com", password_hash=hash_password("password123"), status=UserStatus.active)
    db_session.add(su); await db_session.flush()
    student = Student(user_id=su.id, student_code="STU-2026-0001", full_name="Stu Dent", age=10, phone="1",
                      level_id=1, current_class_id=cls.id, academic_year_id=year.id)
    db_session.add(student); await db_session.commit()

    # login teacher + student
    tlogin = await client.post(f"{API}/auth/login", json={"identifier": "TCH-0001", "password": "password123"})
    th = {"Authorization": f"Bearer {tlogin.json()['access_token']}"}
    slogin = await client.post(f"{API}/auth/login", json={"identifier": "STU-2026-0001", "password": "password123"})
    sh = {"Authorization": f"Bearer {slogin.json()['access_token']}"}

    # teacher posts grade
    g = await client.post(f"{API}/grades", json={
        "student_id": student.id, "subject_id": subj.id, "class_id": cls.id, "semester": "S1", "score": 15,
    }, headers=th)
    assert g.status_code == 201, g.text

    # teacher posts homework
    hw = await client.post(f"{API}/homework", json={
        "class_id": cls.id, "subject_id": subj.id, "title": "Read ch1", "description": "...", "due_date": (date.today() + timedelta(days=3)).isoformat(),
    }, headers=th)
    assert hw.status_code == 201, hw.text

    # student sees grade
    grades = await client.get(f"{API}/grades", headers=sh)
    assert len(grades.json()) == 1 and grades.json()[0]["score"] == "15.00"

    # student sees homework
    hws = await client.get(f"{API}/homework", headers=sh)
    assert len(hws.json()) == 1 and hws.json()[0]["title"] == "Read ch1"

    # notifications: grade + homework
    notifs = await client.get(f"{API}/notifications", headers=sh)
    types = {n["type"] for n in notifs.json()["items"]}
    assert "grade" in types and "homework" in types

    # unread count >= 2
    unc = await client.get(f"{API}/notifications/unread-count", headers=sh)
    assert unc.json()["unread"] >= 2

    # mark read
    nid = notifs.json()["items"][0]["id"]
    mr = await client.post(f"{API}/notifications/{nid}/read", headers=sh)
    assert mr.json()["is_read"] is True


async def test_role_isolation_teacher_cannot_hit_admin(client, db_session):
    tu = User(role=UserRole.teacher, email="t2@x.com", password_hash=hash_password("password123"), status=UserStatus.active)
    db_session.add(tu); await db_session.flush(); db_session.add(Teacher(user_id=tu.id, teacher_code="TCH-0002", full_name="T", phone="1")); await db_session.commit()
    login = await client.post(f"{API}/auth/login", json={"identifier": "TCH-0002", "password": "password123"})
    th = {"Authorization": f"Bearer {login.json()['access_token']}"}
    r = await client.post(f"{API}/levels", json={"name": "X"}, headers=th)
    assert r.status_code == 403
