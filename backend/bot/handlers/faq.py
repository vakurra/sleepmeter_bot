from aiogram import F, Router
from aiogram.types import InputRichBlockDivider, InputRichMessage, Message

from backend.bot.keyboards.reply.start_menu import start_reply_kb
from backend.bot.services.text import TextService


faq_router = Router()


@faq_router.message(F.text == "FAQ")
async def show_faq(message: Message, text: TextService) -> None:
    """Показывает инструкцию по основным сценариям бота."""

    rich_message = InputRichMessage(
        blocks=[
            text.heading("faq-title"),
            InputRichBlockDivider(),
            text.heading("faq-sleep-command", size=2),
            text.paragraph("faq-sleep-description"),
            text.heading("faq-statistics-command", size=2),
            text.paragraph("faq-statistics-description"),
            text.heading("faq-settings-command", size=2),
            text.paragraph("faq-settings-description"),
            text.heading("faq-blog-command", size=2),
            text.paragraph("faq-blog-description"),
            text.heading("faq-support-command", size=2),
            text.paragraph("faq-support-description"),
        ],
    )

    await message.answer_rich(rich_message, reply_markup=start_reply_kb)
