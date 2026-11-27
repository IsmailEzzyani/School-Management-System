# School Management System

A complete, production-ready **single-school** full-stack web application with
three roles — **Student**, **Teacher**, **Admin** — and no organization/tenant
columns.

- **Frontend:** React.js + TypeScript (Vite), React Router v6, Axios, TailwindCSS,
  React Query, React Hook Form + Zod.
- **Backend:** Python + FastAPI, SQLAlchemy 2.x **async**, Pydantic v2, Alembic,
  Uvicorn.
- **Database:** PostgreSQL.
- **Auth:** JWT (access + refresh), bcrypt password hashing, login rate limiting.
- **Infra:** Docker + docker-compose (frontend, backend, postgres).

---

## Quick start (Docker)

```bash
cp .env.example .env          # adjust secrets, esp. JWT_SECRET_KEY + ADMIN_PASSWORD
docker-compose up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000  (OpenAPI docs at `/docs`)
- PostgreSQL: localhost:5432

On backend startup the container runs `alembic upgrade head`, then `python seed.py`.

**Seeded admin:** `ADMIN_EMAIL` / `ADMIN_PASSWORD` from `.env`
(default `ismail.ezzyani.03@gmail.com` / `ismail2003`).
Seed also creates sample levels (Year 1–12), a current 2025-2026 academic year
(weights 0.4/0.6, passing mark 10.0), sample subjects/classes, a demo teacher
(`TCH-0001`, temp password `Teacher123!`, must change on first login,
`teacher@school.local`), and demo students in mixed states (active + pending).

---

## Local development

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# PostgreSQL URL (or sqlite+aiosqlite:///./dev.db for quick local work)
export DATABASE_URL=postgresql+asyncpg://school:school@localhost:5432/school

alembic upgrade head      # apply migrations
python seed.py            # seed data
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
# optional: cp .env.example .env   (VITE_API_BASE_URL)
npm run dev               # http://localhost:5173
```

Frontend env: `VITE_API_BASE_URL` (default `http://localhost:8000/api/v1`).

---

## Run tests (pytest)

```bash
cd backend
pip install -r requirements.txt
python -m pytest -q
```

Tests use an in-memory async SQLite database; no PostgreSQL required.

**Covered (required):**
- Alphabetical assignment — surname-first, capacity fill (`tests/test_assignment.py`)
- Semester average with coefficients (`tests/test_averages.py`)
- Year average with weight_s1/weight_s2, non-equal weights + sum-to-1 validation
- Promotion pass/fail with configurable passing_mark (`tests/test_promotion.py`, `tests/test_promotion_api.py`)
- Promotion idempotency, incomplete handling, alphabetical distribution, weight changes
- Login blocked for pending students — `ACCOUNT_PENDING` (`tests/test_auth.py`)
- Role isolation — student JWT cannot hit teacher/admin endpoints; teacher cannot hit admin

---

## Project structure

```
backend/
  app/
    models/        SQLAlchemy 2.x async models (+ enums)
    schemas/       Pydantic v2 request/response schemas
    routers/       FastAPI routers (see API below)
    services/      business logic (grades, assignment, promotion, notifications, codes)
    core/          config, security (JWT/bcrypt), db, deps, errors, rate_limit
  alembic/         migrations (initial revision generated)
  tests/           pytest suite
  seed.py          idempotent seed script
  Dockerfile

frontend/
  src/
    pages/         role pages (public, student, teacher, admin)
    components/    Layout, ProtectedRoute, shared UI
    api/           axios client + endpoint functions + AuthProvider
    hooks/         (React Query used inline; place for custom hooks)
    types/         TypeScript types
  Dockerfile  nginx.conf
```

---

## API (`/api/v1`, REST)

**Auth** `/auth`
- `POST /auth/register/student/step1` — public; validates email-unique, age 5–100,
  phone; creates `User(role=student,status=pending)` + `Student`, returns
  generated `student_code` (`STU-YYYY-NNNN`).
- `POST /auth/register/student/step2` — sets bcrypt password (min 8 + confirm);
  stays `pending`. Then user is sent to login.
- `POST /auth/login` — single `identifier` (email OR `student_code` OR
  `teacher_code`) + password; auto-detects role; returns JWT access+refresh with
  `role` claim. Distinct codes: `ACCOUNT_PENDING` (403, "Your registration is
  awaiting admin approval."), `INVALID_CREDENTIALS`, `ACCOUNT_DISABLED`. Rate-limited.
- `POST /auth/refresh`, `POST /auth/logout`, `POST /auth/change-password`, `GET /auth/me`.

**Pending flow:** pending students get `403 ACCOUNT_PENDING` on login until an
admin approves. **Admin approval requires selecting a Level** (admin-only; never
age-based): `POST /admin/registrations/{id}/approve {level_id}` → `status=active`,
`academic_year_id=current`, `Notification(type=approval)`. Reject → `status=disabled`
with reason. Teacher/admin accounts are created by admin; teachers get code +
temp password and must change password on first login.

**Routers:** `/students /teachers /classes /levels /subjects /grades /homework
/notifications /programs /exam-periods /academic-years /feedback`
`/admin/registrations /admin/promotion /admin/dashboard`.

**Auth on every protected route:** `Authorization: Bearer <jwt>` + role dependency.
**Consistent error shape:** `{ "detail": ..., "code": ... }`.
**Pagination:** `page`, `page_size` → `{ items, total, page, page_size, pages }`.
**No passwords are ever returned.**

---

## Core business rules (implemented exactly)

### Rule A — Alphabetical class assignment
Assigning unassigned students to classes of a level: sort by `full_name`
(surname = **last word first**, then first name, case-insensitive); fill classes
in **class-name order** up to **capacity** (existing occupants count); admins can
manually override any assignment. Service: `services/assignment_service.py`.
`POST /classes/assign {level_id, academic_year_id?, student_ids?}`.

### Rule B — Averages
Grades 0–20 per subject per semester.
- **Semester average** = Σ(score × coefficient) / Σ(coefficient) over that semester.
- **Year average** = `s1 × weight_s1 + s2 × weight_s2` (weights from `AcademicYear`;
  defaults 0.4/0.6; **must sum to 1**, validated on create + update).
- Promotion/projection only when **both** S1 and S2 averages exist; otherwise
  **incomplete** (excluded from promotion unless admin explicitly overrides).
Service: `services/grades_service.py` + `services/results_service.py`.

### Rule C — End-of-year promotion (admin)
`GET /admin/promotion/preview?academic_year_id=…` → per student: class, S1, S2,
year_average, projected `passed` if `year_average ≥ passing_mark`, incomplete flag.
`POST /admin/promotion/apply {academic_year_id, target_academic_year_id,
overrides[], include_incomplete}`:
- **PASSED** → next higher `Level` (next `id`); **FAILED** → same level; assign to
  classes of that level in the **target year** via Rule A.
- `Enrollment.result = passed|failed`; new target-year enrollment; update
  `student.level_id`, `current_class_id`, `academic_year_id` → target year.
- Create `YearResult(s1,s2,year_average,status,decided_at)`.
- **Historical enrollments/grades preserved** (never deleted).
- **Idempotent per source year** (second apply → 409).
- `passing_mark`, `weight_s1`, `weight_s2` are **per-year configurable**; changing
  them changes computed averages + promotion outcomes.
Service: `services/promotion_service.py`.

### Rule D — Homework notifications
Teacher posts homework → one `Notification(type=homework, related_id=homework.id)`
per student in the class; student sees unread badge; mark read. Grades/feedback
also notify. Admin broadcast to a class. No age-based placement anywhere.

---

## Roles & feature summary

**Student** — dashboard (name/class/level/year/unread); My Results (per
semester/subject, S1/S2/weighted year avg, pass/fail projection once both
semesters have data); My Program; Exam Periods; Notifications (unread badge,
mark read, homework→detail); private Teacher Feedback; End-of-Year Result
(passed/failed + next class). 2-step registration; pending until admin approval.

**Teacher** — dashboard (classes via `TeacherAssignment` + subjects); class
roster; read-only program; grades add/edit/delete; private feedback; homework
(+notifications); profile change password (+ forced first-login change).

**Admin** — dashboard counts + pending count + current year; pending approvals
(approve w/ Level or reject w/ reason); students (search/filter, add, edit, soft
remove, manual class assignment); teachers (add → code+temp pw, edit, remove);
teacher assignments; Levels & Classes CRUD + capacity; Subjects CRUD +
coefficients; Programs; Exam periods; Academic year (create, set current,
weights sum-to-1, passing_mark); Promotion preview→apply; Broadcast.

---

## Frontend routes

Public: `/`, `/register`, `/register/create-password`, `/login`.
Student: `/student/{dashboard,results,program,exams,notifications,feedback,year-result}`.
Teacher: `/teacher/{dashboard,grades,feedback,homework,program}`, `/teacher/classes/:id`.
Admin: `/admin/{dashboard,registrations,students,teachers,classes,levels,subjects,programs,exams,academic-year,promotion}`.
`/change-password`. Shared layout + role-based sidebar + `ProtectedRoute`.
Clear loading / empty / error states.

---

## Configuration

See `.env.example`. Key vars: `DATABASE_URL`, `JWT_SECRET_KEY`,
`ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `CORS_ORIGINS`,
`ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_FULL_NAME`, `POSTGRES_*`,
`VITE_API_BASE_URL`, login rate-limit vars.

## Migrations

```bash
cd backend
alembic upgrade head                 # apply
alembic revision --autogenerate -m "msg"   # new migration
```
