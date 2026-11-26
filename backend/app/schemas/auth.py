"""Auth schemas."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.enums import UserRole, UserStatus

MIN_PASSWORD_LENGTH = 8


class StudentRegisterStep1(BaseModel):
    full_name: str = Field(min_length=1, max_length=255)
    age: int = Field(ge=5, le=100)
    phone: str = Field(min_length=1, max_length=50)
    email: EmailStr

    @field_validator("full_name", "phone")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("must not be blank")
        return v.strip()


class StudentRegisterStep1Response(BaseModel):
    student_code: str
    message: str = "Registration created. Create your password next."


class StudentRegisterStep2(BaseModel):
    student_code: str = Field(min_length=1)
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)
    confirm_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        if "password" in info.data and v != info.data["password"]:
            raise ValueError("passwords do not match")
        return v


class LoginRequest(BaseModel):
    # single identifier: email OR student_code OR teacher_code
    identifier: str = Field(min_length=1)
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: UserRole
    must_change_password: bool = False


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


class ChangePasswordRequest(BaseModel):
    current_password: str | None = None
    new_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)
    confirm_password: str | None = None

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str | None, info) -> str | None:
        if v is not None and "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("passwords do not match")
        return v


class UserPublic(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    role: UserRole
    email: str
    status: UserStatus
    must_change_password: bool


class MeResponse(BaseModel):
    user: UserPublic
    profile: dict | None = None
