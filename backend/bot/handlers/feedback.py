from aiogram import F, Router, html
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from backend.application.admin import AdminApplicationService
from backend.bot.callbacks import decode_feedback_reply
from backend.bot.keyboards.inline.feedback import (
    get_feedback_kb,
    get_feedback_answer_kb,
    get_feedback_answer_cancel_kb,
)
from backend.bot.keyboards.reply.start_menu import start_reply_kb
from backend.bot.states import FeedbackReplyStates, FeedbackStates
from backend.bot.middlewares.admin import AdminMiddleware
from backend.bot.services.text import TextService


feedback_router = Router()
feedback_admin_router = Router()

feedback_admin_router.message.middleware(AdminMiddleware())
feedback_admin_router.callback_query.middleware(AdminMiddleware())

@feedback_router.message(F.text == "Поддержка")
async def start_feedback(message: Message, state: FSMContext, text: TextService):
    """Начинает отправку обратной связи."""

    await state.set_state(FeedbackStates.message)
    await message.answer(text("feedback-start"), reply_markup=get_feedback_kb())


@feedback_router.message(FeedbackStates.message)
async def process_feedback(message: Message, state: FSMContext, text: TextService):
    """Отправляет обратную связь администраторам."""

    if not message.text:
        await message.answer(text("feedback-not-text"))
        return

    admin_ids = await AdminApplicationService().get_admin_ids()

    feedback_text = text(
        "feedback-new",
        full_name=html.quote(message.from_user.full_name),
        username=html.quote(message.from_user.username or "нет"),
        user_id=message.from_user.id,
        message=html.quote(message.text),
    )

    for admin_id in admin_ids:
        await message.bot.send_message(
            chat_id=admin_id,
            text=feedback_text,
            reply_markup=get_feedback_answer_kb(message.from_user.id),
        )

    await state.clear()
    await message.answer(text("feedback-sent"), reply_markup=start_reply_kb)


@feedback_router.callback_query(FeedbackStates.message, F.data == "feedback_cancel")
async def cancel_feedback(call: CallbackQuery, state: FSMContext, text: TextService):
    """Отменяет отправку обратной связи."""

    await state.clear()
    await call.message.edit_text(text("feedback-cancelled"))
    await call.answer()


@feedback_admin_router.callback_query(F.data.startswith("feedback_reply:"))
async def start_feedback_reply(call: CallbackQuery, state: FSMContext, text: TextService):
    """Начинает подготовку ответа пользователю."""

    user_id = decode_feedback_reply(call.data)
    if user_id is None:
        await call.answer()
        return

    await state.set_state(FeedbackReplyStates.message)
    await state.update_data(
        feedback_user_id=user_id,
        feedback_message=call.message.text,
    )

    await call.message.answer(
        text("feedback-reply-start"),
        reply_markup=get_feedback_answer_cancel_kb(),
    )

    await call.answer()


@feedback_admin_router.message(FeedbackReplyStates.message)
async def send_feedback_reply(message: Message, state: FSMContext, text: TextService):
    """Отправляет ответ администратора пользователю."""

    if not message.text:
        await message.answer(text("feedback-not-text"))
        return

    data = await state.get_data()
    user_id = data["feedback_user_id"]

    reply_text = (
        f"<b>{text('feedback-developer-answer-title')}</b>\n\n"
        f"{html.quote(message.text)}"
    )

    try:
        await message.bot.send_message(chat_id=user_id, text=reply_text)
    except TelegramBadRequest:
        await message.answer(text("feedback-reply-error"))
        return

    await state.clear()
    await message.answer(text("feedback-reply-sent"))


@feedback_admin_router.callback_query(FeedbackReplyStates.message, F.data == "feedback_reply_cancel")
async def cancel_feedback_reply(call: CallbackQuery, state: FSMContext, text: TextService):
    """Отменяет ответ на обратную связь."""

    await state.clear()
    await call.message.edit_text(text("feedback-reply-cancelled"))
    await call.answer()
    
