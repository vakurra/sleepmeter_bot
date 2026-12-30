from datetime import date, time
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.api.dependencies.auth import get_current_user
from backend.application.errors import UserNotFoundError
from backend.application.profile import (
    ProfileApplicationService,
    UpdateProfileCommand,
)
from backend.application.statistics import StatisticsApplicationService, StatisticsPeriod
from backend.db.session import engine
from aiogram.types import User as TelegramUser
from backend.api.schemas import (
    ProfileResponse,
    StatisticsResponse,
    UpdateProfileRequest,
    UpdateProfileResponse,
)


app = FastAPI(
    title="Somnus API",
)

STATIC_DIR = "web/static"

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static",
)


@app.get("/")
async def index():
    """Открывает Mini App."""

    return FileResponse(f"{STATIC_DIR}/index.html")


@app.get("/api/health")
async def health():
    """Проверяет доступность API."""

    return {"status": "ok"}


@app.get("/api/health/ready")
async def readiness():
    """Проверяет доступность локальной базы данных для API."""

    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=503,
            detail="База данных недоступна.",
        ) from error

    return {"status": "ready"}


@app.get("/api/profile", response_model=ProfileResponse)
async def get_profile(
    current_user: Annotated[TelegramUser, Depends(get_current_user)],
):
    """Возвращает профиль текущего пользователя."""

    profile = await ProfileApplicationService().get(current_user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден.")
    return _profile_response(profile)


@app.get("/api/statistics", response_model=StatisticsResponse)
async def get_statistics(
    current_user: Annotated[TelegramUser, Depends(get_current_user)],
    period: StatisticsPeriod = "week",
    year: int | None = None,
    month: int | None = None,
    week_start: date | None = None,
):
    """Возвращает статистику сна за календарный период."""

    if period not in ("week", "month"):
        raise HTTPException(
            status_code=400,
            detail="Допустимые периоды: week или month.",
        )

    try:
        result = await StatisticsApplicationService().get(
            user_id=current_user.id,
            period=period,
            year=year,
            month=month,
            week_start=week_start,
        )
    except UserNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail="Пользователь не найден.",
        ) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    return {
        "period": result.period,
        "period_start": result.period_start.isoformat(),
        "period_end": result.period_end.isoformat(),
        "period_days": result.period_days,
        "filled_days": result.summary.filled_days,
        "average_duration": result.summary.average_duration,
        "average_rating": result.summary.average_rating,
        "records": [
            {
                "date": record.record_date.isoformat(),
                "sleep_start": record.sleep_start.strftime("%H:%M"),
                "sleep_end": record.sleep_end.strftime("%H:%M"),
                "sleep_duration": record.sleep_duration,
                "sleep_rating": record.sleep_rating,
            }
            for record in result.records
        ],
    }


@app.patch("/api/profile", response_model=UpdateProfileResponse)
async def update_profile(
    request: UpdateProfileRequest,
    current_user: Annotated[TelegramUser, Depends(get_current_user)],
):
    reminder_time = None
    if request.reminder_time is not None:
        hour, minute = map(int, request.reminder_time.split(":"))
        reminder_time = time(hour, minute)

    try:
        await ProfileApplicationService().update(
            UpdateProfileCommand(
                user_id=current_user.id,
                utc_offset=request.utc_offset,
                reminder_time=reminder_time,
                notifications_enabled=request.notifications_enabled,
            ),
        )
    except UserNotFoundError as error:
        raise HTTPException(status_code=404) from error

    return {"ok": True}


def _profile_response(profile) -> ProfileResponse:
    """Преобразует application profile в HTTP response DTO."""

    return ProfileResponse(
        first_name=profile.first_name,
        username=profile.username,
        utc_offset=profile.utc_offset,
        reminder_time=profile.reminder_time.strftime("%H:%M"),
        notifications_enabled=profile.notifications_enabled,
        streak_days=profile.streak_days,
    )


@app.on_event("shutdown")
async def dispose_database_engine() -> None:
    """Освобождает SQLAlchemy engine при остановке API."""

    await engine.dispose()
