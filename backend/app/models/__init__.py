"""ORM models. Importing this package registers all tables on `Base.metadata`."""

from app.models.base import Base
from app.models.academic_year import AcademicYear
from app.models.admin import Admin
from app.models.enrollment import Enrollment
from app.models.enums import (
    EnrollmentResult,
    NotificationType,
    Semester,
    UserRole,
    UserStatus,
    YearResultStatus,
)
from app.models.exam_period import ExamPeriod
from app.models.feedback import Feedback
from app.models.grade import Grade
from app.models.homework import Homework
from app.models.level import Level
from app.models.notification import Notification
from app.models.program import Program
from app.models.refresh_token import RefreshToken
from app.models.school_class import SchoolClass
from app.models.student import Student
from app.models.subject import Subject
from app.models.teacher import Teacher
from app.models.teacher_assignment import TeacherAssignment
from app.models.user import User
from app.models.year_result import YearResult

__all__ = [
    "Base",
    "AcademicYear",
    "Admin",
    "Enrollment",
    "EnrollmentResult",
    "NotificationType",
    "Semester",
    "UserRole",
    "UserStatus",
    "YearResultStatus",
    "ExamPeriod",
    "Feedback",
    "Grade",
    "Homework",
    "Level",
    "Notification",
    "Program",
    "RefreshToken",
    "SchoolClass",
    "Student",
    "Subject",
    "Teacher",
    "TeacherAssignment",
    "User",
    "YearResult",
]
