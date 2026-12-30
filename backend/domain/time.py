import re
from calendar import monthrange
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


def get_calendar_week_dates(
    utc_offset: int,
    *,
    week_start: date | None = None,
    now: datetime | None = None,
) -> tuple[date, date]:
    """Возвращает границы выбранной локальной календарной недели."""

    local_date = get_local_date(utc_offset, now=now)
    current_week_start = local_date - timedelta(days=local_date.weekday())
    selected_week_start = current_week_start if week_start is None else week_start
    if selected_week_start.weekday() != 0:
        raise ValueError("Неделя должна начинаться с понедельника")
    if selected_week_start > current_week_start:
        raise ValueError("Статистика за будущую неделю недоступна")
    return selected_week_start, selected_week_start + timedelta(days=6)


def get_calendar_month_dates(
    utc_offset: int,
    *,
    year: int | None = None,
    month: int | None = None,
    now: datetime | None = None,
) -> tuple[date, date]:
    """Возвращает границы выбранного локального календарного месяца."""

    local_date = get_local_date(utc_offset, now=now)
    target_year = local_date.year if year is None else year
    target_month = local_date.month if month is None else month

    try:
        month_start = date(target_year, target_month, 1)
    except ValueError as error:
        raise ValueError("Некорректный год или месяц статистики") from error

    current_month = date(local_date.year, local_date.month, 1)
    if month_start > current_month:
        raise ValueError("Статистика за будущий месяц недоступна")

    month_end = date(
        target_year,
        target_month,
        monthrange(target_year, target_month)[1],
    )
    return month_start, month_end
