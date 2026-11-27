# School Management System — Complete Architecture & File-by-File Documentation

This document provides a comprehensive, exhaustive breakdown of the entire School Management System repository. Every file, directory, architectural pattern, database relation, and business logic rule is detailed below.

---

## Table of Contents
1. [High-Level Architecture Overview](#1-high-level-architecture-overview)
2. [Technology Stack](#2-technology-stack)
3. [Root Configuration & Deployment Files](#3-root-configuration--deployment-files)
4. [Backend Architecture & Directory Deep-Dive](#4-backend-architecture--directory-deep-dive)
   - [Core Infrastructure & Settings (`backend/app/core/`)](#41-core-infrastructure--settings-backendappcore)
   - [Database Models (`backend/app/models/`)](#42-database-models-backendappmodels)
   - [Data Validation & Schemas (`backend/app/schemas/`)](#43-data-validation--schemas-backendappschemas)
   - [Business Logic Services (`backend/app/services/`)](#44-business-logic-services-backendappservices)
   - [API Routers (`backend/app/routers/`)](#45-api-routers-backendapprouters)
   - [Migrations & Scripts (`backend/alembic/`, `seed.py`, `entrypoint.sh`)](#46-migrations--scripts)
   - [Test Suite (`backend/tests/`)](#47-test-suite-backendtests)
5. [Frontend Architecture & Directory Deep-Dive](#5-frontend-architecture--directory-deep-dive)
   - [Vite, Build & Tailwind Configuration](#51-vite-build--tailwind-configuration)
   - [Entry Point & Global Routing (`src/main.tsx`, `src/App.tsx`)](#52-entry-point--global-routing)
   - [API Client & Authentication State (`src/api/`)](#53-api-client--authentication-state)
   - [Reusable UI & Navigation Components (`src/components/`)](#54-reusable-ui--navigation-components)
   - [Public & Authentication Pages (`src/pages/`)](#55-public--authentication-pages)
   - [Admin Portal Pages (`src/pages/admin/`)](#56-admin-portal-pages)
   - [Teacher Portal Pages (`src/pages/teacher/`)](#57-teacher-portal-pages)
   - [Student Portal Pages (`src/pages/student/`)](#58-student-portal-pages)
   - [TypeScript Domain Types (`src/types/`)](#59-typescript-domain-types)
6. [Core Business Logic & System Workflows](#6-core-business-logic--system-workflows)
   - [Rule A: Surname-First Alphabetical Class Assignment](#rule-a-surname-first-alphabetical-class-assignment)
   - [Rule B: Weighted Semester & Annual Averages](#rule-b-weighted-semester--annual-averages)
   - [Rule C: Year-End Promotion Engine](#rule-c-year-end-promotion-engine)
   - [Rule D: Event-Driven Notifications](#rule-d-event-driven-notifications)
   - [Rule E: 2-Step Student Self-Registration & Approval Workflow](#rule-e-2-step-student-self-registration--approval-workflow)
7. [Environment Variables Reference](#7-environment-variables-reference)

---

## 1. High-Level Architecture Overview

The system is a production-ready, single-school full-stack management web platform with role-based access control (RBAC) supporting three primary actors:
- **Admin**: School director / registrar who manages academic years, levels, classes, subjects, teacher assignments, student registrations, and automated year-end promotion.
- **Teacher**: Staff who access assigned classes, record/update grades, publish homework assignments, submit private feedback notes, and view curriculum schedules.
- **Student**: Learners who view academic schedules, download homework assignments, check semester/annual grade breakdowns, read teacher feedback, and view their progression/promotion status.

```
+--------------------------------------------------------------------+
|                         CLIENT (Browser)                           |
|      React 18 + TypeScript + Vite + TailwindCSS + React Query      |
+---------------------------------+----------------------------------+
                                  | HTTP / REST (JWT Bearer Auth)
                                  v
+--------------------------------------------------------------------+
|                         BACKEND (FastAPI)                          |
|  Uvicorn -> Starlette / FastAPI -> Middleware (CORS, RateLimit)    |
|  Routers -> Dependencies (Auth, DB) -> Services -> Models (SQLA 2) |
+---------------------------------+----------------------------------+
                                  | Async DB Driver (asyncpg / aiosqlite)
                                  v
+--------------------------------------------------------------------+
|                        DATABASE (PostgreSQL / SQLite)              |
|          Relational Schema managed via Alembic Migrations          |
+--------------------------------------------------------------------+
```

---

## 2. Technology Stack

- **Backend:**
  - Python 3.14 / 3.11+
  - **FastAPI**: Modern, asynchronous web framework for RESTful APIs.
  - **Uvicorn**: Lightning-fast ASGI server implementation.
  - **SQLAlchemy 2.0 (Async)**: Declarative ORM using asynchronous session pools.
  - **Pydantic v2 & Pydantic Settings**: Schema definition, serialization, and environment configuration.
  - **Alembic**: Database schema migrations.
  - **PyJWT & Passlib / Bcrypt**: Secure token generation (access + refresh) and password hashing.
  - **Pytest + Pytest-Asyncio + Httpx**: Automated test execution against an in-memory SQLite engine.

- **Frontend:**
  - **React 18**: UI rendering library with functional components and hooks.
  - **TypeScript**: Strict type-checking across schemas, components, and API responses.
  - **Vite 5**: Fast build tooling and Hot Module Replacement (HMR).
  - **TailwindCSS 3**: Utility-first CSS framework for clean, responsive interfaces.
  - **React Router DOM v6**: Client-side routing, protected routes, and redirects.
  - **React Hook Form + Zod**: Controlled, validated forms with custom schema errors.
  - **TanStack React Query v5**: Server-state synchronization, query caching, and mutations.
  - **Axios**: HTTP requests with automatic authorization header injection and 401 token refresh interceptors.

---

## 3. Root Configuration & Deployment Files

- [`.env`](file:///c:/laragon/www/the%20real%20project/SYS/.env): Active local environment file defining application runtime secrets, database connection strings, JWT algorithms, CORS origins, and default admin seed credentials.
- [`.env.example`](file:///c:/laragon/www/the%20real%20project/SYS/.env.example): Template documenting all necessary environment variables with secure production defaults.
- [`docker-compose.yml`](file:///c:/laragon/www/the%20real%20project/SYS/docker-compose.yml): Multi-container Docker configuration orchestrating:
  - `postgres`: PostgreSQL 16 Alpine database with health checks and persistent volume storage (`postgres_data`).
  - `backend`: Python FastAPI application listening on port `8000`, depending on database readiness.
  - `frontend`: Production Nginx container serving compiled Vite static assets on port `5173`.
- [`README.md`](file:///c:/laragon/www/the%20real%20project/SYS/README.md): Primary technical overview covering quick-start commands, local development setup, credentials, and feature lists.
- [`run.txt`](file:///c:/laragon/www/the%20real%20project/SYS/run.txt): Developer scratchpad/reference notes for local startup scripts.
- [`.gitignore`](file:///c:/laragon/www/the%20real%20project/SYS/.gitignore): Configures git to ignore virtual environments (`.venv`), bytecode (`__pycache__`), build outputs (`dist/`), local databases (`*.db`), and node modules.
- [`.gitattributes`](file:///c:/laragon/www/the%20real%20project/SYS/.gitattributes): Enforces consistent line-ending handling (LF/CRLF) across different operating systems.

---

## 4. Backend Architecture & Directory Deep-Dive

Located in `backend/`:

### 4.1. Core Infrastructure & Settings (`backend/app/core/`)

- [`config.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/core/config.py):
  Defines the `Settings` class using Pydantic's `BaseSettings`. Loads variables from `.env` or system environment. Manages `DATABASE_URL`, `JWT_SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `LOGIN_RATE_LIMIT_ATTEMPTS`, `CORS_ORIGINS`, and initial admin seed credentials (`ADMIN_EMAIL`, `ADMIN_PASSWORD`).
- [`db.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/core/db.py):
  Initializes SQLAlchemy's async engine (`create_async_engine`) and async session factory (`AsyncSessionLocal`). Provides the `get_db()` async generator dependency used in FastAPI endpoints for transactional database sessions with automatic rollbacks on unhandled exceptions.
- [`deps.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/core/deps.py):
  FastAPI dependency injection module:
  - `get_current_user`: Extracts the Bearer token from the `Authorization` header, decodes and verifies the JWT, and loads the active user from the database.
  - `require_role(*roles)`: Role-Based Access Control (RBAC) guard factory. Raises an HTTP 403 Forbidden error if the user's role does not match permitted roles.
  - Specialized dependencies: `require_admin`, `require_teacher`, `require_student`.
- [`security.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/core/security.py):
  Cryptographic utility functions:
  - `hash_password(plain_password)`: Hashes passwords using bcrypt with salt rounds.
  - `verify_password(plain_password, hashed_password)`: Compares plain input against stored hash.
  - `create_access_token(data, expires_delta)`: Creates short-lived HS256 JWT access tokens containing user ID and role claims.
  - `create_refresh_token(data)`: Generates long-lived refresh tokens stored as secure hashes in the database.
- [`errors.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/core/errors.py):
  Custom application exception classes (e.g., `AppError`, `NotFoundError`, `ConflictError`, `ValidationError`) and exception handlers ensuring uniform JSON error responses across the entire API: `{ "detail": "...", "code": "..." }`.
- [`rate_limit.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/core/rate_limit.py):
  In-memory IP/identifier rate-limiter guarding the `/auth/login` endpoint to prevent brute-force credential stuffing. Blocks further attempts once threshold is exceeded within the configured window.

---

### 4.2. Database Models (`backend/app/models/`)

All models inherit from `Base` (`base.py`) which provides standard metadata and declarative mapping.

- [`enums.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/enums.py):
  Defines database enumeration types:
  - `UserRole`: `admin`, `teacher`, `student`.
  - `UserStatus`: `active`, `pending`, `disabled`.
  - `Semester`: `S1`, `S2`.
  - `EnrollmentResult`: `passed`, `failed`, `incomplete`.
  - `NotificationType`: `approval`, `homework`, `grade`, `feedback`, `broadcast`.
- [`user.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/user.py):
  Central authentication entity (`users` table). Contains `id`, `email`, `password_hash`, `role`, `status`, `must_change_password`, and timestamps.
- [`admin.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/admin.py):
  One-to-one extension (`admins` table) linked to `users.id`, holding `full_name`.
- [`teacher.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/teacher.py):
  Teacher profile (`teachers` table). Contains unique `teacher_code` (e.g., `TCH-0001`), `full_name`, `phone`, and foreign key to `users.id`.
- [`student.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/student.py):
  Student profile (`students` table). Holds `student_code` (e.g., `STU-2026-0001`), `full_name`, `age`, `phone`, foreign keys to `level_id`, `current_class_id`, `academic_year_id`, and `users.id`.
- [`level.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/level.py):
  Academic hierarchy grade/level (`levels` table, e.g., "Year 1", "Year 2", ..., "Year 12").
- [`school_class.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/school_class.py):
  Section/classroom instances (`classes` table, e.g., "1-A", "1-B"). Belongs to a `Level` and an `AcademicYear`. Has an integer `capacity` limit.
- [`subject.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/subject.py):
  Courses taught (`subjects` table, e.g., Mathematics, English). Defines a `coefficient` (credit weight) used in GPA calculations.
- [`academic_year.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/academic_year.py):
  School calendar year (`academic_years` table, e.g., "2025-2026"). Holds `is_current` boolean, `start_date`, `end_date`, `weight_s1` (e.g., 0.4), `weight_s2` (e.g., 0.6), and `passing_mark` (e.g., 10.0 / 20.0).
- [`teacher_assignment.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/teacher_assignment.py):
  Join model linking a `Teacher` to a `SchoolClass` and a `Subject`.
- [`enrollment.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/enrollment.py):
  Historical and active enrollment records of students in specific classes per academic year. Stores final outcome (`passed`, `failed`).
- [`grade.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/grade.py):
  Individual student assessment scores (`grades` table). Links `student_id`, `subject_id`, `class_id`, `teacher_id`, `semester` (S1/S2), and `score` (0.00 to 20.00).
- [`year_result.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/year_result.py):
  Frozen annual academic report card per student. Stores computed S1 average, S2 average, weighted year average, outcome status (`passed`/`failed`), and promotion decision timestamp.
- [`homework.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/homework.py):
  Assignments created by teachers. Includes `title`, `description`, `due_date`, linked to a specific class and subject.
- [`feedback.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/feedback.py):
  Private pedagogical feedback notes written by teachers for individual students.
- [`notification.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/notification.py):
  In-app notifications for students (e.g., registration approved, new homework posted, grade published). Has `read` boolean flag.
- [`program.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/program.py):
  Weekly class schedule/timetable (`programs` table) specifying day of week, start time, end time, room, class, and subject.
- [`exam_period.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/exam_period.py):
  Scheduled examination sessions specifying dates, times, and exam types.
- [`refresh_token.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/models/refresh_token.py):
  Stores cryptographically hashed refresh tokens linked to user sessions with expiration dates and revocation flags.

---

### 4.3. Data Validation & Schemas (`backend/app/schemas/`)

Pydantic schemas responsible for HTTP request validation and response serialization.

- [`common.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/common.py): Generic schemas, including `PaginatedResponse[T]` (`items`, `total`, `page`, `page_size`, `pages`) and standard status responses.
- [`auth.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/auth.py): Schemas for `LoginRequest`, `TokenResponse`, `RegisterStep1Request`, `RegisterStep2Request`, `ChangePasswordRequest`, and `CurrentUserResponse`.
- [`admin_registration.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/admin_registration.py): Schemas for reviewing pending students: approval (with required `level_id`) and rejection (with reason).
- [`academic_year.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/academic_year.py): Creation/update schemas enforcing that `weight_s1 + weight_s2 == 1.0`.
- [`school_class.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/school_class.py): Class creation/update schemas with capacity validation and automatic assignment request schemas.
- [`student.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/student.py): Schemas for student creation, editing, roster listings, and filter queries.
- [`teacher.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/teacher.py): Teacher creation schemas (generating temporary credentials) and assignment schemas.
- [`subject.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/subject.py): Subject CRUD schemas with positive coefficient constraints.
- [`level.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/level.py): Grade level schemas.
- [`grade.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/grade.py): Grade recording schemas validating scores between 0.00 and 20.00.
- [`homework.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/homework.py): Homework posting and detail schemas.
- [`feedback.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/feedback.py): Teacher feedback creation and read schemas.
- [`notification.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/notification.py): Notification display and unread count schemas.
- [`program.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/program.py): Schedule timetable schemas.
- [`exam_period.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/exam_period.py): Exam schedule schemas.
- [`promotion.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/promotion.py): Promotion preview, projection, and application payload schemas.
- [`enrollment.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/schemas/enrollment.py): Historical enrollment representation schemas.

---

### 4.4. Business Logic Services (`backend/app/services/`)

Contains pure domain business rules isolated from HTTP routing.

- [`assignment_service.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/services/assignment_service.py):
  Implements **Rule A** (Alphabetical Class Distribution). Parses full names to extract surnames (last token), sorts students alphabetically (case-insensitive), and distributes unassigned students across sections in alphabetical order up to their declared capacity.
- [`codes.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/services/codes.py):
  Generates human-readable identifiers:
  - Students: `STU-YYYY-NNNN` (e.g., `STU-2026-0001`).
  - Teachers: `TCH-NNNN` (e.g., `TCH-0001`).
- [`grades_service.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/services/grades_service.py):
  Calculates coefficient-weighted semester averages:
  $$\text{Semester Average} = \frac{\sum (\text{score} \times \text{coefficient})}{\sum \text{coefficient}}$$
- [`results_service.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/services/results_service.py):
  Computes annual weighted averages based on the academic year configuration:
  $$\text{Year Average} = (\text{S1} \times \text{weight\_s1}) + (\text{S2} \times \text{weight\_s2})$$
  Flags records as `incomplete` if either S1 or S2 is missing.
- [`promotion_service.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/services/promotion_service.py):
  Implements **Rule C** (End-of-Year Promotion Engine).
  - Previews promotion status against the passing threshold (`passing_mark`, default 10.0/20).
  - Promotes passing students to the subsequent Level ($ID + 1$) and retains failing students at the current Level.
  - Automatically redistributes promoted and repeating cohorts into classes in the target year using `assignment_service.py`.
  - Ensures strict idempotency: prevents applying promotion twice to the same source academic year.
- [`notification_service.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/services/notification_service.py):
  Creates and dispatches in-app notification rows for students upon events such as admin account approval, teacher homework publication, or new grade entries.

---

### 4.5. API Routers (`backend/app/routers/`)

FastAPI routers exposing REST endpoints prefixed with `/api/v1`:

- [`auth.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/auth.py):
  - `POST /auth/register/student/step1`: Public endpoint; creates pending student account and issues `student_code`.
  - `POST /auth/register/student/step2`: Public endpoint; sets password.
  - `POST /auth/login`: Authenticates via email, student code, or teacher code; enforces rate limits and pending account blocks.
  - `POST /auth/refresh`: Issues new access tokens using valid refresh tokens.
  - `POST /auth/change-password`: Updates password (clearing the `must_change_password` flag).
  - `GET /auth/me`: Returns profile of the authenticated user.
- [`admin_dashboard.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/admin_dashboard.py): Aggregate statistics for school admins (total students, pending registrations, active teachers, current year).
- [`admin_registrations.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/admin_registrations.py): Endpoints to list pending registrations, approve with level assignment, or reject.
- [`admin_promotion.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/admin_promotion.py): Endpoints to preview and apply year-end promotion.
- [`students.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/students.py): Student CRUD, profile queries, personal results, and year-end report retrieval.
- [`teachers.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/teachers.py): Teacher management, teacher assignments to classes, and class roster retrieval.
- [`classes.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/classes.py): Class section CRUD and triggers for alphabetical auto-assignment.
- [`levels.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/levels.py): Grade level CRUD.
- [`subjects.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/subjects.py): Subject CRUD and coefficient management.
- [`grades.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/grades.py): Grade entry, modification, deletion, and semester summary calculations.
- [`homework.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/homework.py): Teacher homework creation and student assignment viewing.
- [`feedback.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/feedback.py): Private feedback posting and student viewing.
- [`notifications.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/notifications.py): Notification listing, unread count queries, and mark-as-read endpoints.
- [`programs.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/programs.py): Timetable schedule creation and viewing.
- [`exam_periods.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/exam_periods.py): Exam calendar scheduling and retrieval.
- [`academic_years.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/routers/academic_years.py): Academic year configuration (setting active year, weights, and passing mark).
- [`main.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/app/main.py): Application entrypoint. Instantiates FastAPI, attaches CORS middleware, registers exception handlers, mounts all routers, and provides a `/health` endpoint.

---

### 4.6. Migrations & Scripts

- [`alembic.ini`](file:///c:/laragon/www/the%20real%20project/SYS/backend/alembic.ini): Alembic migration tool configuration.
- [`alembic/env.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/alembic/env.py): Asynchronous migration environment script; connects via `settings.DATABASE_URL` and points to `Base.metadata`.
- [`alembic/versions/a2993d202dce_initial.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/alembic/versions/a2993d202dce_initial.py): Initial migration script defining all database tables, columns, indexes, foreign keys, and constraints.
- [`seed.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/seed.py):
  Idempotent database seeder. Creates:
  - Default Admin (`ismail.ezzyani.03@gmail.com` / `ismail2003`).
  - 12 standard grade levels ("Year 1" through "Year 12").
  - Current academic year (2025–2026, weights 0.4 / 0.6, passing mark 10.0).
  - Core academic subjects with coefficients (Math, English, Science, etc.).
  - Demo classroom sections (1-A, 1-B, etc.).
  - Demo teacher (`teacher@school.local`, code `TCH-0001`).
  - Active and pending demo students (`STU-2026-0001`, `STU-2026-0002`).
- [`entrypoint.sh`](file:///c:/laragon/www/the%20real%20project/SYS/backend/entrypoint.sh): Docker startup shell script. Polls PostgreSQL until the socket accepts connections, runs `alembic upgrade head`, runs `python seed.py`, and launches Uvicorn.
- [`Dockerfile`](file:///c:/laragon/www/the%20real%20project/SYS/backend/Dockerfile): Container specification using Python 3.11-slim, installing dependencies from `requirements.txt`.
- [`requirements.txt`](file:///c:/laragon/www/the%20real%20project/SYS/backend/requirements.txt): Pinned backend Python dependencies.

---

### 4.7. Test Suite (`backend/tests/`)

- [`conftest.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/tests/conftest.py): Pytest configuration providing isolated in-memory SQLite fixtures (`sqlite+aiosqlite:///:memory:`) and an `AsyncClient` HTTP fixture overriding `get_db`.
- [`pytest.ini`](file:///c:/laragon/www/the%20real%20project/SYS/backend/pytest.ini): Configures pytest to automatically run asyncio test coroutines.
- [`test_auth.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/tests/test_auth.py): Verifies 2-step student registration, pending login blocks (`ACCOUNT_PENDING`), credential verification, and RBAC endpoint isolation.
- [`test_assignment.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/tests/test_assignment.py): Tests alphabetical surname extraction and capacity-limited class assignment algorithms.
- [`test_averages.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/tests/test_averages.py): Tests coefficient-weighted semester averages and annual weighted average formulas.
- [`test_promotion.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/tests/test_promotion.py): Tests promotion logic: passing/failing outcomes, incomplete semester handling, and target-year enrollment creation.
- [`test_promotion_api.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/tests/test_promotion_api.py): Tests the HTTP preview and apply endpoints for year-end promotions, including idempotency checks.
- [`test_teacher_student_flow.py`](file:///c:/laragon/www/the%20real%20project/SYS/backend/tests/test_teacher_student_flow.py): End-to-end integration test verifying teacher homework creation, grade entry, and student notification receipt.

---

## 5. Frontend Architecture & Directory Deep-Dive

Located in `frontend/`:

### 5.1. Vite, Build & Tailwind Configuration

- [`package.json`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/package.json): Defines npm scripts (`dev`, `build`, `preview`) and frontend dependencies (React, Vite, React Router, TailwindCSS, React Query, Axios, React Hook Form, Zod).
- [`vite.config.ts`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/vite.config.ts): Configures the Vite dev server and React plugin.
- [`tailwind.config.js`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/tailwind.config.js): Configures Tailwind content scanning paths, colors, typography, and styling rules.
- [`postcss.config.js`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/postcss.config.js): Integrates TailwindCSS and Autoprefixer into the CSS compilation pipeline.
- [`tsconfig.json`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/tsconfig.json): TypeScript configuration enforcing strict types and modern ECMAScript standards.
- [`nginx.conf`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/nginx.conf): Production Nginx web server configuration with SPA fallback routing (`try_files $uri $uri/ /index.html;`).
- [`Dockerfile`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/Dockerfile): Multi-stage container build compiling React assets and serving them via Nginx Alpine.

---

### 5.2. Entry Point & Global Routing

- [`index.html`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/index.html): HTML page hosting `<div id="root"></div>`.
- [`src/main.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/main.tsx): React application entry point. Mounts the root component with `QueryClientProvider` and `BrowserRouter`.
- [`src/index.css`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/index.css): Imports Tailwind layers (`@tailwind base; @tailwind components; @tailwind utilities;`).
- [`src/App.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/App.tsx):
  Defines the complete client-side routing table. Implements route guards (`ProtectedRoute`), maps public pages, student portals, teacher dashboards, and admin modules.

---

### 5.3. API Client & Authentication State (`src/api/`)

- [`client.ts`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/api/client.ts):
  Central Axios instance configured with `baseURL: import.meta.env.VITE_API_BASE_URL`. Includes:
  - Request interceptor: Automatically injects `Authorization: Bearer <token>` from local storage.
  - Response interceptor: Catches 401 errors and attempts transparent token refresh using `/auth/refresh` before retrying failed requests.
- [`auth.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/api/auth.tsx):
  Provides `AuthProvider` context and `useAuth()` custom hook. Manages active user state, login submission, token persistence, logout cleanup, and role checks.
- [`endpoints.ts`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/api/endpoints.ts):
  Typed API client functions covering every backend endpoint (auth, registrations, classes, grades, promotion, notifications, etc.).

---

### 5.4. Reusable UI & Navigation Components (`src/components/`)

- [`ui.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/components/ui.tsx):
  Shared UI design system components: `Button`, `Card`, `Modal`, `Table`, `Badge`, `Input`, `Select`, `Alert`, and `LoadingSpinner`.
- [`Layout.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/components/Layout.tsx):
  Master application shell. Renders the top navigation header (user profile, unread notification counter, logout) and dynamic role-based sidebar (Admin, Teacher, or Student links).
- [`ProtectedRoute.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/components/ProtectedRoute.tsx):
  Route guard that checks authentication and enforces role permissions, redirecting unauthenticated users to `/login` or unauthorized users to their designated home route.

---

### 5.5. Public & Authentication Pages (`src/pages/`)

- [`Landing.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/Landing.tsx): Welcome page introducing the school platform with portal links.
- [`Login.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/Login.tsx): Universal login form accepting an email, student code, or teacher code plus password. Displays specific alerts for pending approvals (`ACCOUNT_PENDING`) or disabled accounts.
- [`Register.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/Register.tsx): Step 1 of student self-registration (full name, email, phone, age). Receives an assigned `student_code`.
- [`RegisterCreatePassword.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/RegisterCreatePassword.tsx): Step 2 of student self-registration; sets and confirms password.
- [`ChangePassword.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/ChangePassword.tsx): Password change interface, required for teachers on first login.

---

### 5.6. Admin Portal Pages (`src/pages/admin/`)

- [`AdminDashboard.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/admin/AdminDashboard.tsx): Key statistics dashboard: student enrollment totals, active teachers, pending applicants, and current academic year.
- [`AdminRegistrations.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/admin/AdminRegistrations.tsx): Review queue for pending student applicants. Allows approving an applicant into a specific Grade Level or rejecting them with feedback.
- [`AdminStudents.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/admin/AdminStudents.tsx): Student management interface (filter by level/class, manual class reassignments, profile edits).
- [`AdminTeachers.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/admin/AdminTeachers.tsx): Teacher roster management. Creating a teacher generates their code and temporary credentials; also handles assigning teachers to class subjects.
- [`AdminClasses.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/admin/AdminClasses.tsx): Classroom section management. Set room capacity limits and trigger alphabetical automatic student assignment.
- [`AdminLevels.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/admin/AdminLevels.tsx): Add and organize educational levels (Year 1–12).
- [`AdminSubjects.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/admin/AdminSubjects.tsx): Subject catalog management and credit coefficient weights.
- [`AdminAcademicYear.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/admin/AdminAcademicYear.tsx): Academic year setup. Set the active year, configure semester weights (S1 + S2 = 1.0), and adjust passing grade thresholds.
- [`AdminPromotion.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/admin/AdminPromotion.tsx): Two-step year-end promotion workflow: preview computed student GPAs with projected promotion/retention, then apply decisions to advance cohorts to target-year classes.
- [`AdminPrograms.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/admin/AdminPrograms.tsx): Timetable scheduler for class periods.
- [`AdminExams.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/admin/AdminExams.tsx): Exam calendar management.

---

### 5.7. Teacher Portal Pages (`src/pages/teacher/`)

- [`TeacherDashboard.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/teacher/TeacherDashboard.tsx): Overview of assigned classes, subjects, and quick actions.
- [`TeacherClassDetail.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/teacher/TeacherClassDetail.tsx): Class roster view displaying enrolled students and their contact info.
- [`TeacherGrades.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/teacher/TeacherGrades.tsx): Spreadsheet-like grade entry interface for recording student scores (0–20) for S1 and S2.
- [`TeacherHomework.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/teacher/TeacherHomework.tsx): Homework creation interface that triggers automated notifications to enrolled students.
- [`TeacherFeedback.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/teacher/TeacherFeedback.tsx): Interface for writing private pedagogical notes for specific students.
- [`TeacherProgram.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/teacher/TeacherProgram.tsx): View personal weekly teaching timetable.

---

### 5.8. Student Portal Pages (`src/pages/student/`)

- [`StudentDashboard.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/student/StudentDashboard.tsx): Student home showing assigned class, grade level, academic year, and unread notification alerts.
- [`StudentResults.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/student/StudentResults.tsx): Detailed academic report displaying subject grades, coefficients, computed semester averages, and weighted annual averages.
- [`StudentHomeworkDetail.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/student/StudentHomeworkDetail.tsx): Assignment details viewer with due dates and teacher instructions.
- [`StudentFeedback.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/student/StudentFeedback.tsx): Feed of personal feedback and guidance messages from teachers.
- [`StudentNotifications.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/student/StudentNotifications.tsx): Inbox of alerts (homework assignments, grade postings, approvals) with read/unread status.
- [`StudentProgram.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/student/StudentProgram.tsx): View class weekly course timetable.
- [`StudentExams.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/student/StudentExams.tsx): View upcoming examination dates and room assignments.
- [`StudentYearResult.tsx`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/pages/student/StudentYearResult.tsx): Official end-of-year result card showing pass/fail status and promoted grade level.

---

### 5.9. TypeScript Domain Types (`src/types/`)

- [`index.ts`](file:///c:/laragon/www/the%20real%20project/SYS/frontend/src/types/index.ts):
  Central TypeScript interface definitions mirroring backend models and schemas: `User`, `Student`, `Teacher`, `Admin`, `SchoolClass`, `Level`, `Subject`, `Grade`, `Homework`, `Feedback`, `Notification`, `AcademicYear`, `Program`, `ExamPeriod`, `PromotionPreview`, `SemesterAverage`, and `YearResult`.

---

## 6. Core Business Logic & System Workflows

### Rule A: Surname-First Alphabetical Class Assignment
- Implemented in: `backend/app/services/assignment_service.py`
- Unassigned students in a Grade Level are sorted using the last word of their `full_name` as the surname:
  - Example: "John von Neumann" $\rightarrow$ surname "Neumann", first name "John von".
  - Sorting is case-insensitive.
- Classroom sections within the Level are filled in alphabetical order (e.g., Section A, then Section B) up to each section's configured `capacity`.
- Manual administrator assignments override automatic distribution.

### Rule B: Weighted Semester & Annual Averages
- Implemented in: `backend/app/services/grades_service.py` & `results_service.py`
- Grading scale: 0.00 to 20.00 per subject.
- **Semester Average:**
  $$\text{Semester Average} = \frac{\sum (\text{score}_i \times \text{coefficient}_i)}{\sum \text{coefficient}_i}$$
- **Annual Average:**
  $$\text{Year Average} = (\text{S1 Average} \times \text{weight\_s1}) + (\text{S2 Average} \times \text{weight\_s2})$$
  *(Default weights: S1 = 0.4, S2 = 0.6. The sum of weights must equal 1.0).*
- An annual average is only computed if grades exist for **both** S1 and S2; otherwise, the student's status remains `incomplete`.

### Rule C: Year-End Promotion Engine
- Implemented in: `backend/app/services/promotion_service.py`
- Controlled via two stages:
  1. `GET /api/v1/admin/promotion/preview?academic_year_id=...`: Calculates preview outcomes without altering the database.
  2. `POST /api/v1/admin/promotion/apply`: Writes decisions to the database.
- Outcome logic:
  - **Passed** ($\text{Year Average} \ge \text{passing\_mark}$): Student advances to Level $N + 1$.
  - **Failed** ($\text{Year Average} < \text{passing\_mark}$): Student repeats Level $N$.
- Promoted and repeating cohorts are automatically placed into sections for the new academic year using Rule A.
- Prior year academic records and grades are preserved in the `enrollments` and `year_results` tables.
- Applying promotion for an academic year is idempotent; re-running for the same source year returns an HTTP 409 Conflict error.

### Rule D: Event-Driven Notifications
- Implemented in: `backend/app/services/notification_service.py`
- Triggers:
  - **Homework Assigned**: A notification is automatically dispatched to all students enrolled in the class.
  - **Grade Entered/Updated**: The student receives an alert about the updated grade.
  - **Account Approved**: The newly approved student is notified of their active enrollment.

### Rule E: 2-Step Student Self-Registration & Approval Workflow
1. **Public Step 1 (`/register`)**: Student submits basic details (`full_name`, `email`, `phone`, `age`). The system creates a `pending` user and returns an assigned `student_code` (`STU-YYYY-NNNN`).
2. **Public Step 2 (`/register/create-password`)**: Student sets their password.
3. **Login Protection**: Attempts to log in while pending return an HTTP 403 `ACCOUNT_PENDING` error.
4. **Admin Approval**: An administrator reviews the registration, selects an initial Grade Level, and approves the account. The user status changes to `active`, an initial enrollment is created, and the student can then log in.

---

## 7. Environment Variables Reference

| Variable Name | Default / Example Value | Description |
| :--- | :--- | :--- |
| `APP_NAME` | `School Management System` | System display name |
| `ENVIRONMENT` | `production` or `development` | Runtime environment mode |
| `DATABASE_URL` | `postgresql+asyncpg://school:school@postgres:5432/school` | Async SQLAlchemy database connection URL |
| `JWT_SECRET_KEY` | *(Secret random string)* | Secret key for signing HS256 JWT tokens |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Expiry duration for access tokens |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Expiry duration for refresh tokens |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed CORS origins for browser API calls |
| `LOGIN_RATE_LIMIT_ATTEMPTS` | `5` | Maximum failed login attempts allowed |
| `LOGIN_RATE_LIMIT_WINDOW_SECONDS` | `300` | Rate limiting evaluation window in seconds |
| `ADMIN_EMAIL` | `ismail.ezzyani.03@gmail.com` | Default seeded administrator email |
| `ADMIN_PASSWORD` | `ismail2003` | Default seeded administrator password |
| `ADMIN_FULL_NAME` | `School Admin` | Administrator full name |
| `POSTGRES_USER` | `school` | PostgreSQL username |
| `POSTGRES_PASSWORD` | `school` | PostgreSQL password |
| `POSTGRES_DB` | `school` | PostgreSQL database name |
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | Backend API base URL consumed by Vite frontend |
