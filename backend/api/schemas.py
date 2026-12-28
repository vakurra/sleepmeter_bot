from pydantic import BaseModel
from pydantic import field_validator
from typing import Literal

from backend.domain.time import validate_reminder_time, validate_utc_offset


class UpdateProfileRequest(BaseModel):
    utc_offset: int | None = None
    reminder_time: str | None = None
    notifications_enabled: bool | None = None

    @field_validator("utc_offset")
    @classmethod
    def validate_utc_offset(cls, value: int | None) -> int | None:
        return validate_utc_offset(value)

    @field_validator("reminder_time")
    @classmethod
    def validate_reminder_time(cls, value: str | None) -> str | None:
        return validate_reminder_time(value)


class ProfileResponse(BaseModel):
    first_name: str | None
    username: str | None
    utc_offset: int
    reminder_time: str
    notifications_enabled: bool
    streak_days: int


class SleepRecordResponse(BaseModel):
    date: str
    sleep_start: str
    sleep_end: str
    sleep_duration: int
    sleep_rating: int


class StatisticsResponse(BaseModel):
    period: Literal["week", "month"]
    period_start: str
    period_end: str
    period_days: int
    filled_days: int
    average_duration: int | None
    average_rating: float | None
    records: list[SleepRecordResponse]


class UpdateProfileResponse(BaseModel):
    ok: bool
