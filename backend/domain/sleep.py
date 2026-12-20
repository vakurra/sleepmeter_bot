from datetime import date, datetime, time, timedelta


def calculate_sleep_duration(sleep_start: time, sleep_end: time) -> int:
    """Returns sleep duration in minutes, including an overnight transition."""

    sleep_start_dt = datetime.combine(date.min, sleep_start)
    sleep_end_dt = datetime.combine(date.min, sleep_end)

    if sleep_end_dt <= sleep_start_dt:
        sleep_end_dt += timedelta(days=1)

    return int((sleep_end_dt - sleep_start_dt).total_seconds() // 60)
