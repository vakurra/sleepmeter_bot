import re
from datetime import date, datetime, time as clock_time, timedelta, timezone


UTC_OFFSET_MIN = -6
UTC_OFFSET_MAX = 12


def validate_utc_offset(value: int | None) -> int | None:
    """Проверяет целочисленное смещение пользователя относительно UTC."""

    if value is not None and not UTC_OFFSET_MIN <= value <= UTC_OFFSET_MAX:
        raise ValueError("utc_offset должен быть от -6 до 12")
    return value


def validate_reminder_time(value: str | None) -> str | None:
    """Проверяет строковое время ежедневного напоминания в формате HH:MM."""

    if value is None:
        return value

    if not re.fullmatch(r"\d{2}:\d{2}", value):
        raise ValueError("reminder_time должен иметь формат HH:MM")

    try:
        clock_time.fromisoformat(value)
    except ValueError as error:
        raise ValueError("reminder_time содержит некорректное время") from error

    return value


def get_local_datetime(
    utc_offset: int,
    *,
    now: datetime | None = None,
) -> datetime:
    """Возвращает локальные дату и время по текущей fixed-offset модели."""

    current_utc = now or datetime.now(timezone.utc)
    return current_utc + timedelta(hours=utc_offset)


def get_local_date(
    utc_offset: int,
    *,
    now: datetime | None = None,
) -> date:
    """Возвращает локальную дату пользователя по целочисленному смещению."""

    return get_local_datetime(utc_offset, now=now).date()


def get_period_dates(
    utc_offset: int,
    days: int,
    *,
    now: datetime | None = None,
) -> tuple[date, date]:
    """Возвращает включительные границы локального периода статистики."""

    local_date = get_local_date(utc_offset, now=now)
    return local_date - timedelta(days=days - 1), local_date
