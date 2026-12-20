from aiogram import F, Router
from aiogram.methods import SendRichMessage
from aiogram.types import Message, InputRichMessage

from backend.application.statistics import StatisticsApplicationService
from backend.bot.services.text import TextService


statistics_router = Router()


async def send_statistics(message: Message, days: int, text: TextService):
    """Формирует и отправляет статистику сна за указанный период."""

    result = await StatisticsApplicationService().get(
        user_id=message.from_user.id,
        days=days,
    )

    if not result.records:
        await message.answer(text("statistics-empty", days=days))
        return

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

    rich_message = InputRichMessage(
        blocks=[
            text.heading("statistics-title", days=days),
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
                average_rating=summary.average_rating,
            ),
            text.table(
                "statistics-table",
                striped=True,
                rows="\n".join(rows),
            ),
        ],
    )

    await message.bot(
        SendRichMessage(
            chat_id=message.chat.id,
            rich_message=rich_message,
        )
    )


@statistics_router.message(F.text == "Статистика за 7 дней")
async def get_week_statistics(message: Message, text: TextService):
    """Отправляет статистику сна за последние 7 дней."""

    await send_statistics(message, 7, text)


@statistics_router.message(F.text == "Статистика за месяц")
async def get_month_statistics(message: Message, text: TextService):
    """Отправляет статистику сна за последние 30 дней."""

    await send_statistics(message, 30, text)
