from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import InputRichMessage, Message, CallbackQuery, InputRichBlockDivider
from backend.bot.middlewares.admin import AdminMiddleware

from backend.bot.keyboards.reply.admin_menu import admin_reply_kb
from backend.bot.keyboards.reply.start_menu import start_reply_kb
from backend.bot.services.text import TextService


admin_router = Router()
admin_router.message.middleware(AdminMiddleware())
admin_router.callback_query.middleware(AdminMiddleware())


@admin_router.message(Command("admin"))
async def admin_command(message: Message, text: TextService):
    """Открывает админское меню."""

    rich_message = InputRichMessage(
        blocks=[
            text.heading("admin-panel-title"),
            InputRichBlockDivider(),
        ],
    )
    await message.answer_rich(rich_message, reply_markup=admin_reply_kb)


@admin_router.message(F.text == "В главное меню")
async def back_to_main_menu(message: Message, text: TextService):
    """Возвращает администратора в основное меню бота."""

    await message.answer(
        text("start-return", name=message.from_user.first_name),
        reply_markup=start_reply_kb,
    )
