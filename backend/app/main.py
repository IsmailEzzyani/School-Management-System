"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.routers import (
    academic_years,
    admin_dashboard,
    admin_promotion,
    admin_registrations,
    auth,
    classes,
    exam_periods,
    feedback,
    grades,
    homework,
    levels,
    notifications,
    programs,
    students,
    subjects,
    teachers,
)

API_PREFIX = settings.API_V1_PREFIX


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description="Single-school management system API (Student / Teacher / Admin).",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    routers = [
        auth.router,
        students.router,
        teachers.router,
        classes.router,
        levels.router,
        subjects.router,
        grades.router,
        homework.router,
        notifications.router,
        programs.router,
        exam_periods.router,
        academic_years.router,
        feedback.router,
        admin_dashboard.router,
        admin_registrations.router,
        admin_promotion.router,
    ]
    for router in routers:
        app.include_router(router, prefix=API_PREFIX)

    @app.get("/health", tags=["health"])
    async def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
