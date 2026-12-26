from aiogram import F, Router
from aiogram.types import InputRichMessage, InputRichBlockDivider, Message

from backend.application.admin import AdminApplicationService
from backend.bot.middlewares.admin import AdminMiddleware
from backend.bot.services.text import TextService


analytics_router = Router()
analytics_router.message.middleware(AdminMiddleware())


@analytics_router.message(F.text == "Аналитика")
async def show_analytics(message: Message, text: TextService):
    """Показывает количество новых записей за текущий день."""

    count = await AdminApplicationService().get_today_new_records_count()
    await message.answer_rich(
        InputRichMessage(
            blocks=[
                text.heading("admin-analytics-title"),
                InputRichBlockDivider(),
                text.paragraph(
                    "admin-analytics-today-records",
                    count=count,
                ),
            ],
        ),
    )
