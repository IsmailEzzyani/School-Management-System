"""Auth: pending blocking (ACCOUNT_PENDING), login, role isolation."""

from __future__ import annotations

from sqlalchemy import select

from app.models.academic_year import AcademicYear
from app.models.admin import Admin
from app.models.enums import UserRole, UserStatus
from app.models.user import User

API = "/api/v1"


async def test_pending_student_login_blocked(client, db_session):
    # Step 1
    r1 = await client.post(f"{API}/auth/register/student/step1", json={
        "full_name": "Pending Pete", "age": 12, "phone": "123", "email": "pete@x.com",
    })
    assert r1.status_code == 201, r1.text
    code = r1.json()["student_code"]
    assert code.startswith("STU-")

    # Step 2
    r2 = await client.post(f"{API}/auth/register/student/step2", json={
        "student_code": code, "password": "password123", "confirm_password": "password123",
    })
    assert r2.status_code == 200, r2.text

    # Login while pending -> 403 ACCOUNT_PENDING
    r3 = await client.post(f"{API}/auth/login", json={"identifier": code, "password": "password123"})
    assert r3.status_code == 403, r3.text
    assert r3.json()["code"] == "ACCOUNT_PENDING"


async def test_invalid_credentials(client, db_session):
    r = await client.post(f"{API}/auth/login", json={"identifier": "nobody@x.com", "password": "x"})
    assert r.status_code == 401
    assert r.json()["code"] == "INVALID_CREDENTIALS"


async def _make_admin(db, email="admin@x.com", password="adminpass"):
    from app.core.security import hash_password
    u = User(role=UserRole.admin, email=email, password_hash=hash_password(password), status=UserStatus.active)
    db.add(u); await db.flush()
    db.add(Admin(user_id=u.id, full_name="Admin")); await db.commit()
    return u


async def test_full_registration_then_admin_approval_then_login(client, db_session):
    from app.models.level import Level
    from app.models.academic_year import AcademicYear
    from datetime import date
    db_session.add(Level(name="Year 1"))
    db_session.add(AcademicYear(label="2025-2026", start_date=date(2025,9,1), end_date=date(2026,6,30), is_current=True))
    await db_session.commit()
    admin = await _make_admin(db_session)

    # student registers
    r1 = await client.post(f"{API}/auth/register/student/step1", json={"full_name":"Sam Student","age":11,"phone":"1","email":"sam@x.com"})
    code = r1.json()["student_code"]
    await client.post(f"{API}/auth/register/student/step2", json={"student_code":code,"password":"password123","confirm_password":"password123"})

    # admin login
    alogin = await client.post(f"{API}/auth/login", json={"identifier":"admin@x.com","password":"adminpass"})
    assert alogin.status_code == 200, alogin.text
    atoken = alogin.json()["access_token"]
    h = {"Authorization": f"Bearer {atoken}"}

    # pending count
    pc = await client.get(f"{API}/admin/registrations/count", headers=h)
    assert pc.json()["pending"] == 1

    # student id
    student = (await db_session.execute(select(__import__("app.models.student", fromlist=["Student"]).Student))).scalars().first()
    # approve requires level
    appr = await client.post(f"{API}/admin/registrations/{student.id}/approve", json={"level_id": 1}, headers=h)
    assert appr.status_code == 200, appr.text

    # notification approval created
    from app.models.notification import Notification
    notifs = (await db_session.execute(select(Notification).where(Notification.student_id == student.id))).scalars().all()
    assert any(n.type.value == "approval" for n in notifs)

    # student can now login
    slogin = await client.post(f"{API}/auth/login", json={"identifier": code, "password": "password123"})
    assert slogin.status_code == 200, slogin.text
    assert slogin.json()["role"] == "student"


async def test_role_isolation_student_cannot_hit_teacher_or_admin(client, db_session):
    from app.core.security import hash_password
    from app.models.student import Student
    u = User(role=UserRole.student, email="stu@x.com", password_hash=hash_password("password123"), status=UserStatus.active)
    db_session.add(u); await db_session.flush()
    db_session.add(Student(user_id=u.id, student_code="STU-1", full_name="Stu", age=10, phone="1")); await db_session.commit()

    login = await client.post(f"{API}/auth/login", json={"identifier":"stu@x.com","password":"password123"})
    token = login.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    # admin endpoint -> 403
    r_admin = await client.get(f"{API}/admin/dashboard", headers=h)
    assert r_admin.status_code == 403
    # teacher endpoint -> 403
    r_teacher = await client.post(f"{API}/grades", json={"student_id":1,"subject_id":1,"class_id":1,"semester":"S1","score":10}, headers=h)
    assert r_teacher.status_code == 403
    # unauthenticated -> 401
    r_none = await client.get(f"{API}/admin/dashboard")
    assert r_none.status_code == 401


async def test_teacher_login_by_code_or_email(client, db_session):
    from app.core.security import hash_password
    from app.models.teacher import Teacher
    u = User(role=UserRole.teacher, email="teach@x.com", password_hash=hash_password("password123"), status=UserStatus.active)
    db_session.add(u); await db_session.flush()
    db_session.add(Teacher(user_id=u.id, teacher_code="TCH-0001", full_name="Teach", phone="1")); await db_session.commit()

    by_code = await client.post(f"{API}/auth/login", json={"identifier":"TCH-0001","password":"password123"})
    assert by_code.status_code == 200
    by_email = await client.post(f"{API}/auth/login", json={"identifier":"teach@x.com","password":"password123"})
    assert by_email.status_code == 200
    assert by_email.json()["role"] == "teacher"
