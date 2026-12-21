from datetime import time

from aiogram import F, Router, Bot, html
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    CallbackQuery,
    InputRichBlockDivider,
    InputRichMessage,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)

from backend.application.errors import UserNotFoundError
from backend.application.admin import AdminApplicationService
from backend.application.profile import (
    ProfileApplicationService,
    UpdateProfileCommand,
)
from backend.bot.callbacks import decode_support_amount
from backend.bot.keyboards.inline.settings import (
    get_settings_kb,
    get_settings_reminder_time_kb,
    get_settings_utc_offset_kb,
    get_support_options,
)
from backend.bot.services.text import TextService


settings_router = Router()


@settings_router.callback_query(F.data == "support_dev")
async def choose_support(call: CallbackQuery, text: TextService):
    """Открывает выбор суммы поддержки из настроек."""

    await call.message.edit_text(
        text("feedback-support"),
        reply_markup=get_support_options(),
    )
    await call.answer()


@settings_router.callback_query(F.data == "support_back")
async def support_back(call: CallbackQuery, text: TextService):
    """Возвращает пользователя к настройкам."""

    await edit_settings(call, text)


@settings_router.callback_query(F.data.startswith("support_amount:"))
async def support_dev(call: CallbackQuery, text: TextService):
    """Создает счет на поддержку проекта."""

    amount = decode_support_amount(call.data)
    if amount is None:
        await call.answer()
        return
    await call.answer()

    await call.bot.send_invoice(
        chat_id=call.from_user.id,
        title=text("support-payment-title"),
        description=text("support-payment-description"),
        payload=f"support_{amount}",
        provider_token="",
        currency="XTR",
        prices=[
            LabeledPrice(
                label=text("support-payment-label"),
                amount=amount,
            )
        ],
    )


@settings_router.pre_checkout_query()
async def process_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    """Подтверждает предварительную проверку платежа."""

    await pre_checkout_query.answer(ok=True)


@settings_router.message(F.successful_payment)
async def successful_payment(message: Message, text: TextService):
    """Подтверждает успешную оплату поддержки."""

    payment = message.successful_payment
    admin_text = text(
        "support-payment-admin",
        full_name=html.quote(message.from_user.full_name),
        username=html.quote(message.from_user.username or "нет"),
        user_id=message.from_user.id,
        amount=payment.total_amount,
        currency=payment.currency,
        transaction_id=payment.telegram_payment_charge_id,
    )

    for admin_id in await AdminApplicationService().get_admin_ids():
        await message.bot.send_message(chat_id=admin_id, text=admin_text)

    await message.answer(
        text("support-payment-success"),
        message_effect_id="5159385139981059251",
    )


@settings_router.message(Command("refund"))
async def cmd_refund(
    message: Message,
    bot: Bot,
    command: CommandObject,
    text: TextService,
):
    """Возвращает звезды по ID транзакции."""

    transaction_id = command.args

    if transaction_id is None:
        await message.answer(text("refund-missing-id"))
        return

    try:
        await bot.refund_star_payment(
            user_id=message.from_user.id,
            telegram_payment_charge_id=transaction_id,
        )

        await message.answer(text("refund-success"))

    except TelegramBadRequest as e:
        if "CHARGE_ALREADY_REFUNDED" in e.message:
            await message.answer(text("refund-already-refunded"))
        else:
            await message.answer(text("refund-invalid-id"))


@settings_router.message(Command("paysupport"))
async def cmd_paysupport(message: Message, text: TextService):
    """Информация о возврате звезд."""

    await message.answer(text("paysupport"))


def get_settings_table(user, text: TextService):
    
    msk_offset = user.utc_offset - 3

    if msk_offset == 0:
        timezone_text = "Москва"
    elif msk_offset > 0:
        timezone_text = f"Мск +{msk_offset}"
    else:
        timezone_text = f"Мск {msk_offset}"

    notifications_text = (
        "Включены"
        if user.notifications_enabled
        else "Выключены"
    )

    return text.table(
        "settings-table",
        header=False,
        striped=True,
        timezone=timezone_text,
        reminder_time=user.reminder_time.strftime("%H:%M"),
        notifications=notifications_text,
    )


async def send_settings(message: Message, text: TextService):
    user = await ProfileApplicationService().get(message.from_user.id)

    if user is None:
        return

    rich_message = InputRichMessage(
        blocks=[
            text.heading("settings-title"),
            InputRichBlockDivider(),
            get_settings_table(user, text),
        ],
    )

    await message.answer_rich(
        rich_message,
        reply_markup=get_settings_kb(user.notifications_enabled),
    )


async def edit_settings(call: CallbackQuery, text: TextService, success_text: str | None = None):
    user = await ProfileApplicationService().get(call.from_user.id)

    if user is None:
        await call.answer()
        return

    rich_message = InputRichMessage(
        blocks=[
            text.heading("settings-title"),
            InputRichBlockDivider(),
            get_settings_table(user, text),
        ],
    )

    await call.message.edit_text(
        rich_message=rich_message,
        reply_markup=get_settings_kb(user.notifications_enabled),
    )

    await call.answer(success_text)


@settings_router.message(F.text == "Настройки")
async def get_settings(message: Message, text: TextService):
    """Открывает настройки пользователя."""

    await send_settings(message, text)


@settings_router.callback_query(F.data == "settings_utc_offset")
async def select_utc_offset(call: CallbackQuery, text: TextService):
    """Открывает выбор часового пояса."""

    await call.message.edit_text(
        text("settings-utc-offset"),
        reply_markup=get_settings_utc_offset_kb(),
    )

    await call.answer()


@settings_router.callback_query(F.data.startswith("settings_msk_"))
async def update_utc_offset(call: CallbackQuery, text: TextService):
    """Изменяет часовой пояс пользователя."""

    msk_offset = int(call.data.removeprefix("settings_msk_"))
    utc_offset = msk_offset + 3

    try:
        await ProfileApplicationService().update(
            UpdateProfileCommand(
                user_id=call.from_user.id,
                utc_offset=utc_offset,
            ),
        )
    except UserNotFoundError:
        await call.answer()
        return

    await edit_settings(call, text, text("settings-timezone-changed"))


@settings_router.callback_query(F.data == "settings_reminder_time")
async def select_reminder_time(call: CallbackQuery, text: TextService):
    """Открывает выбор времени напоминания."""

    await call.message.edit_text(
        text("settings-reminder-time"),
        reply_markup=get_settings_reminder_time_kb(),
    )

    await call.answer()


@settings_router.callback_query(F.data.startswith("settings_time_"))
async def update_reminder_time(call: CallbackQuery, text: TextService):
    """Изменяет время ежедневного напоминания."""

    selected_time = call.data.removeprefix("settings_time_")
    hour, minute = map(int, selected_time.split(":"))
    reminder_time = time(hour, minute)

    try:
        await ProfileApplicationService().update(
            UpdateProfileCommand(
                user_id=call.from_user.id,
                reminder_time=reminder_time,
            ),
        )
    except UserNotFoundError:
        await call.answer()
        return

    await edit_settings(
        call,
        text,
        text(
            "settings-reminder-time-changed",
            time=reminder_time.strftime("%H:%M"),
        ),
    )


@settings_router.callback_query(F.data == "settings_notifications")
async def toggle_notifications(call: CallbackQuery, text: TextService):
    """Включает или отключает ежедневные уведомления."""

    profile_service = ProfileApplicationService()
    user = await profile_service.get(call.from_user.id)
    if user is None:
        await call.answer()
        return

    notifications_enabled = not user.notifications_enabled
    try:
        await profile_service.update(
            UpdateProfileCommand(
                user_id=call.from_user.id,
                notifications_enabled=notifications_enabled,
            ),
        )
    except UserNotFoundError:
        await call.answer()
        return

    success_text = text(
        "settings-notifications-enabled"
        if notifications_enabled
        else "settings-notifications-disabled"
    )

    await edit_settings(call, text, success_text)


@settings_router.callback_query(F.data == "settings_back")
async def back_to_settings(call: CallbackQuery, text: TextService):
    """Возвращает пользователя в меню настроек."""

    await edit_settings(call, text)
