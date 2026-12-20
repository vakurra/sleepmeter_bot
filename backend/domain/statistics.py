from collections.abc import Sequence
from dataclasses import dataclass

from backend.db.models import SleepRecord
from backend.domain.time import get_period_dates


@dataclass(frozen=True)
class SleepStatisticsSummary:
    filled_days: int
    total_duration: int
    average_duration: int | None
    average_rating: float | None


def summarize_records(
    records: Sequence[SleepRecord],
) -> SleepStatisticsSummary:
    """Calculates common statistics without depending on Telegram or HTTP."""

    if not records:
        return SleepStatisticsSummary(
            filled_days=0,
            total_duration=0,
            average_duration=None,
            average_rating=None,
        )

    total_duration = sum(record.sleep_duration for record in records)
    return SleepStatisticsSummary(
        filled_days=len(records),
        total_duration=total_duration,
        average_duration=total_duration // len(records),
        average_rating=round(
            sum(record.sleep_rating for record in records) / len(records),
            2,
        ),
    )
