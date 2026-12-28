from collections.abc import Sequence
from datetime import date, timedelta


def calculate_current_streak(
    record_dates: Sequence[date],
    current_date: date,
) -> int:
    """Возвращает актуальную длину последней непрерывной серии записей."""

    if not record_dates:
        return 0

    unique_dates = sorted(set(record_dates), reverse=True)
    if unique_dates[0] < current_date - timedelta(days=1):
        return 0

    streak = 1
    for current, previous in zip(unique_dates, unique_dates[1:]):
        if current - previous != timedelta(days=1):
            break
        streak += 1
    return streak
