"""Auth router — registration, login, refresh, logout, password change."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.errors import (
    ACCOUNT_DISABLED,
    ACCOUNT_PENDING,
    CONFLICT,
    INVALID_CREDENTIALS,
    NOT_FOUND,
    TOKEN_INVALID,
    UNAUTHORIZED,
    VALIDATION_ERROR,
    AppError,
)
from app.core.rate_limit import login_rate_limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    refresh_token_expiry,
    verify_password,
)
from app.models.admin import Admin
from app.models.enums import UserRole, UserStatus
from app.models.refresh_token import RefreshToken
from app.models.student import Student
from app.models.teacher import Teacher
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    LogoutRequest,
    MeResponse,
    RefreshRequest,
    StudentRegisterStep1,
    StudentRegisterStep1Response,
    StudentRegisterStep2,
    TokenResponse,
    UserPublic,
)
from app.services.codes import generate_student_code

router = APIRouter(prefix="/auth", tags=["auth"])


# --------------------------------------------------------------------------
# Student 2-step registration (public)
# --------------------------------------------------------------------------


@router.post("/register/student/step1", response_model=StudentRegisterStep1Response, status_code=201)
async def register_student_step1(
    payload: StudentRegisterStep1, db: AsyncSession = Depends(get_db)
) -> StudentRegisterStep1Response:
    email = payload.email.lower().strip()
    existing = await db.execute(select(User).where(func.lower(User.email) == email))
    if existing.scalars().first() is not None:
        raise AppError(409, "A user with this email already exists.", CONFLICT)

    user = User(role=UserRole.student, email=email, password_hash=None, status=UserStatus.pending)
    db.add(user)
    await db.flush()  # assign user.id

    student_code = await generate_student_code(db)
    student = Student(
        user_id=user.id,
        student_code=student_code,
        full_name=payload.full_name,
        age=payload.age,
        phone=payload.phone,
        level_id=None,  # Level assigned ONLY by admin on approval
        current_class_id=None,
        academic_year_id=None,
    )
    db.add(student)
    await db.commit()
    return StudentRegisterStep1Response(student_code=student_code)


@router.post("/register/student/step2", response_model=dict)
async def register_student_step2(
    payload: StudentRegisterStep2, db: AsyncSession = Depends(get_db)
) -> dict:
    result = await db.execute(
        select(Student).where(func.lower(Student.student_code) == payload.student_code.lower().strip())
    )
    student = result.scalars().first()
    if student is None:
        raise AppError(404, "Student code not found.", NOT_FOUND)
    user = await db.get(User, student.user_id)
    if user is None:
        raise AppError(404, "User not found.", NOT_FOUND)
    if user.status != UserStatus.pending:
        raise AppError(409, "Registration is no longer pending.", CONFLICT)

    user.password_hash = hash_password(payload.password)
    await db.commit()
    return {"message": "Password created. Awaiting admin approval.", "status": user.status.value}


# --------------------------------------------------------------------------
# Login (single page, role auto-detected by identifier)
# --------------------------------------------------------------------------


async def _find_user_by_identifier(db: AsyncSession, identifier: str) -> User | None:
    ident = identifier.strip()
    lowered = ident.lower()

    # by email
    user = (await db.execute(select(User).where(func.lower(User.email) == lowered))).scalars().first()
    if user is not None:
        return user

    # by student_code
    student = (
        await db.execute(select(Student).where(func.lower(Student.student_code) == lowered))
    ).scalars().first()
    if student is not None:
        return await db.get(User, student.user_id)

    # by teacher_code
    teacher = (
        await db.execute(select(Teacher).where(func.lower(Teacher.teacher_code) == lowered))
    ).scalars().first()
    if teacher is not None:
        return await db.get(User, teacher.user_id)

    return None


async def _issue_tokens(db: AsyncSession, user: User) -> TokenResponse:
    access = create_access_token(user.id, user.role.value)
    refresh = create_refresh_token(user.id)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(refresh),
            expires_at=refresh_token_expiry(),
            revoked=False,
        )
    )
    await db.commit()
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        role=user.role,
        must_change_password=user.must_change_password,
    )


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{client_ip}:{payload.identifier.lower()}"
    login_rate_limiter.check(rate_key)

    user = await _find_user_by_identifier(db, payload.identifier)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise AppError(401, "Invalid credentials.", INVALID_CREDENTIALS)

    if user.status == UserStatus.pending:
        raise AppError(403, "Your registration is awaiting admin approval.", ACCOUNT_PENDING)
    if user.status == UserStatus.disabled:
        raise AppError(403, "Account disabled.", ACCOUNT_DISABLED)

    login_rate_limiter.reset(rate_key)
    return await _issue_tokens(db, user)


# --------------------------------------------------------------------------
# Refresh / logout
# --------------------------------------------------------------------------


@router.post("/refresh", response_model=TokenResponse)
async def refresh(payload: RefreshRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    try:
        claims = decode_token(payload.refresh_token)
    except Exception as exc:  # noqa: BLE001
        raise AppError(401, "Invalid refresh token.", TOKEN_INVALID) from exc
    if claims.get("type") != "refresh":
        raise AppError(401, "Invalid refresh token.", TOKEN_INVALID)

    token_hash = hash_token(payload.refresh_token)
    record = (
        await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    ).scalars().first()
    if record is None or record.revoked:
        raise AppError(401, "Refresh token revoked or unknown.", TOKEN_INVALID)

    user = await db.get(User, int(claims["sub"]))
    if user is None:
        raise AppError(401, "User not found.", UNAUTHORIZED)
    if user.status != UserStatus.active:
        raise AppError(403, "Account not active.", ACCOUNT_DISABLED)

    # rotate
    record.revoked = True
    return await _issue_tokens(db, user)


@router.post("/logout", response_model=dict)
async def logout(payload: LogoutRequest, db: AsyncSession = Depends(get_db)) -> dict:
    if payload.refresh_token:
        token_hash = hash_token(payload.refresh_token)
        record = (
            await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
        ).scalars().first()
        if record is not None:
            record.revoked = True
            await db.commit()
    return {"message": "Logged out."}


# --------------------------------------------------------------------------
# Change password (incl. forced first-login change for teachers)
# --------------------------------------------------------------------------


@router.post("/change-password", response_model=dict)
async def change_password(
    payload: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if user.password_hash and payload.current_password is not None:
        if not verify_password(payload.current_password, user.password_hash):
            raise AppError(401, "Current password is incorrect.", INVALID_CREDENTIALS)
    if payload.confirm_password is not None and payload.confirm_password != payload.new_password:
        raise AppError(400, "Passwords do not match.", VALIDATION_ERROR)

    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = False
    await db.commit()
    return {"message": "Password updated."}


@router.get("/me", response_model=MeResponse)
async def me(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> MeResponse:
    profile: dict | None = None
    if user.role == UserRole.student:
        s = (await db.execute(select(Student).where(Student.user_id == user.id))).scalars().first()
        profile = _student_profile(s)
    elif user.role == UserRole.teacher:
        t = (await db.execute(select(Teacher).where(Teacher.user_id == user.id))).scalars().first()
        profile = {
            "id": t.id if t else None,
            "teacher_code": t.teacher_code if t else None,
            "full_name": t.full_name if t else None,
            "phone": t.phone if t else None,
        }
    elif user.role == UserRole.admin:
        a = (await db.execute(select(Admin).where(Admin.user_id == user.id))).scalars().first()
        profile = {"id": a.id if a else None, "full_name": a.full_name if a else None}

    return MeResponse(user=UserPublic.model_validate(user), profile=profile)


def _student_profile(s: Student | None) -> dict | None:
    if s is None:
        return None
    return {
        "id": s.id,
        "student_code": s.student_code,
        "full_name": s.full_name,
        "age": s.age,
        "phone": s.phone,
        "level_id": s.level_id,
        "current_class_id": s.current_class_id,
        "academic_year_id": s.academic_year_id,
    }

