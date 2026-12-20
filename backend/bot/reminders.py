import logging
from datetime import datetime, timezone

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from backend.application.reminders import ReminderApplicationService, ReminderClaim
from backend.bot.keyboards.inline.sleep_record import get_sleep_start_kb
from backend.bot.states import SleepRecordStates
from backend.bot.services.text import TextService


logger = logging.getLogger(__name__)
text = TextService()


def _is_unreachable_chat_error(error: Exception) -> bool:
    """Определяет, что Telegram-чат больше недоступен для бота."""

    if isinstance(error, TelegramForbiddenError):
        return True
    if not isinstance(error, TelegramBadRequest):
        return False
    message = str(error).lower()
    return "chat not found" in message or "user is deactivated" in message


async def _clear_reminder_state(state, user_id: int, reminder_claimed: bool) -> None:
    """Очищает FSM только после успешного claim."""

    if state is None or not reminder_claimed:
        return
    try:
        await state.clear()
    except Exception:
        logger.exception("Не удалось очистить FSM пользователя %s", user_id)


async def _cleanup_failed_reminder(
    *,
    state,
    user_id: int,
    reminder_claimed: bool,
    claim: ReminderClaim | None,
    reminder_service: ReminderApplicationService,
) -> None:
    """Очищает FSM и возвращает claim после обычной ошибки доставки."""

    await _clear_reminder_state(state, user_id, reminder_claimed)
    if reminder_claimed and claim is not None:
        try:
            await reminder_service.release_claim(claim)
        except Exception:
            logger.exception("Не удалось снять claim напоминания для пользователя %s", user_id)


async def process_reminders(bot: Bot, dp: Dispatcher) -> None:
    """Обрабатывает напоминания через Telegram/FSM adapter."""

    current_utc = datetime.now(timezone.utc)
    reminder_service = ReminderApplicationService()
    candidate_ids = await reminder_service.get_candidate_ids()

    for user_id in candidate_ids:
        reminder_claimed = False
        state = None
        claim = None

        try:
            state = dp.fsm.get_context(
                bot=bot,
                chat_id=user_id,
                user_id=user_id,
            )
            if await state.get_state() is not None:
                continue

            claim = await reminder_service.claim(
                user_id=user_id,
                current_utc=current_utc,
            )
            if claim is None:
                continue
            reminder_claimed = True

            if await state.get_state() is not None:
                await reminder_service.release_claim(claim)
                reminder_claimed = False
                claim = None
                continue

            await state.set_state(SleepRecordStates.sleep_start)
            await state.update_data(
                record_date=claim.local_date.isoformat(),
                edit_mode=False,
            )

            await bot.send_message(
                chat_id=user_id,
                text=text(
                    "sleep-record-start-notification",
                    record_date=claim.local_date.strftime("%d.%m.%Y"),
                ),
                reply_markup=get_sleep_start_kb(),
            )

        except (TelegramForbiddenError, TelegramBadRequest) as error:
            if not _is_unreachable_chat_error(error):
                logger.exception("Ошибка Telegram API для пользователя %s", user_id)
                await _cleanup_failed_reminder(
                    state=state,
                    user_id=user_id,
                    reminder_claimed=reminder_claimed,
                    claim=claim,
                    reminder_service=reminder_service,
                )
                continue

            if isinstance(error, TelegramForbiddenError):
                logger.warning(
                    "Пользователь %s заблокировал бота. Отключаем уведомления.",
                    user_id,
                )
            else:
                logger.debug("Chat %s недоступен в Telegram. Отключаем уведомления.", user_id)

            try:
                await reminder_service.disable_notifications(user_id)
            except Exception:
                logger.exception("Не удалось отключить уведомления для пользователя %s", user_id)
            await _clear_reminder_state(state, user_id, reminder_claimed)

        except Exception:
            logger.exception("Ошибка обработки напоминания для пользователя %s", user_id)
            await _cleanup_failed_reminder(
                state=state,
                user_id=user_id,
                reminder_claimed=reminder_claimed,
                claim=claim,
                reminder_service=reminder_service,
            )
