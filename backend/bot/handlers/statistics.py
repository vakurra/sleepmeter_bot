from aiogram import F, Router
from aiogram.methods import SendRichMessage
from aiogram.types import InputRichBlockDivider, InputRichMessage, Message

from backend.application.statistics import StatisticsApplicationService, StatisticsResult
from backend.bot.services.text import TextService


statistics_router = Router()


def _format_average_duration(result: StatisticsResult) -> str:
    """Форматирует среднюю продолжительность сна."""

    average_duration = result.summary.average_duration or 0
    average_hours, average_minutes = divmod(average_duration, 60)
    return (
        f"{average_hours} ч"
        if average_minutes == 0
        else f"{average_hours} ч {average_minutes} мин"
    )


def build_statistics_blocks(
    result: StatisticsResult,
    days: int,
    period_title_key: str,
    table_title_key: str,
    text: TextService,
) -> list:
    """Формирует блоки статистики и сворачиваемую таблицу периода."""

    summary = result.summary
    average_duration = summary.average_duration or 0
    average_hours, average_minutes = divmod(average_duration, 60)

    average_duration_text = (
        f"{average_hours} ч"
        if average_minutes == 0
        else f"{average_hours} ч {average_minutes} мин"
    )

    rows = []

    for record in result.records:
        hours, minutes = divmod(record.sleep_duration, 60)

        duration_text = (
            f"{hours} ч"
            if minutes == 0
            else f"{hours} ч {minutes} мин"
        )

        rating = "⭐" * record.sleep_rating

        rows.append(
            f"{record.record_date:%d.%m} | "
            f"{record.sleep_start:%H:%M} | "
            f"{record.sleep_end:%H:%M} | "
            f"{duration_text} | "
            f"{rating}"
        )

    return [
        text.heading(period_title_key, size=2),
        text.paragraph(
            "statistics-filled-days",
            filled_days=len(result.records),
            days=days,
        ),
        text.paragraph(
            "statistics-average-duration",
            average_duration=average_duration_text,
        ),
        text.paragraph(
            "statistics-average-rating",
            average_rating=summary.average_rating or 0,
        ),
        text.details(
            table_title_key,
            [
                text.table(
                    "statistics-table",
                    striped=True,
                    rows="\n".join(rows),
                ),
            ],
            is_open=False,
        ),
    ]


async def send_statistics(message: Message, text: TextService):
    """Формирует и отправляет общую статистику за неделю и месяц."""

    service = StatisticsApplicationService()
    week_result = await service.get(
        user_id=message.from_user.id,
        days=7,
    )
    month_result = await service.get(
        user_id=message.from_user.id,
        days=30,
    )
    all_time_result = await service.get_all(user_id=message.from_user.id)

    rich_message = InputRichMessage(
        blocks=[
            text.heading("statistics-title"),
            InputRichBlockDivider(),
            *build_statistics_blocks(
                week_result,
                7,
                "statistics-week-title",
                "statistics-week-table-title",
                text,
            ),
            *build_statistics_blocks(
                month_result,
                30,
                "statistics-month-title",
                "statistics-month-table-title",
                text,
            ),
            text.heading("statistics-all-time-title", size=2),
            text.paragraph(
                "statistics-total-records",
                total_records=len(all_time_result.records),
            ),
            text.paragraph(
                "statistics-all-time-average-duration",
                average_duration=_format_average_duration(all_time_result),
            ),
            text.paragraph(
                "statistics-all-time-average-rating",
                average_rating=all_time_result.summary.average_rating or 0,
            ),
        ],
    )

    await message.bot(
        SendRichMessage(
            chat_id=message.chat.id,
            rich_message=rich_message,
        )
    )


@statistics_router.message(F.text == "Статистика")
async def get_statistics(message: Message, text: TextService):
    """Отправляет статистику сна за последнюю неделю и месяц."""

    await send_statistics(message, text)
