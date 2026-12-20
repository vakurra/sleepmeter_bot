import unittest
from datetime import datetime, time, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.methods import GetChat

from backend.application.reminders import ReminderClaim
from backend.bot.reminders import (
    _cleanup_failed_reminder,
    _is_unreachable_chat_error,
    _clear_reminder_state,
    process_reminders,
)


class ReminderTelegramErrorTests(unittest.TestCase):
    method = GetChat(chat_id=1)

    def test_chat_not_found_is_unreachable(self):
        error = TelegramBadRequest(self.method, "chat not found")

        self.assertTrue(_is_unreachable_chat_error(error))

    def test_deactivated_user_is_unreachable(self):
        error = TelegramBadRequest(self.method, "user is deactivated")

        self.assertTrue(_is_unreachable_chat_error(error))

    def test_forbidden_chat_is_unreachable(self):
        error = TelegramForbiddenError(self.method, "bot was blocked by the user")

        self.assertTrue(_is_unreachable_chat_error(error))

    def test_unrelated_bad_request_is_not_suppressed(self):
        error = TelegramBadRequest(self.method, "message is too long")

        self.assertFalse(_is_unreachable_chat_error(error))


class ReminderCleanupTests(unittest.IsolatedAsyncioTestCase):
    async def test_cleanup_releases_claim_after_clearing_fsm(self):
        """Проверяет очистку FSM и снятие claim после ошибки отправки."""

        state = SimpleNamespace(clear=AsyncMock())
        reminder_date = datetime(2026, 12, 20, tzinfo=timezone.utc).date()
        previous_date = datetime(2026, 12, 19, tzinfo=timezone.utc).date()

        with patch(
                "backend.bot.reminders.ReminderApplicationService",
                return_value=SimpleNamespace(release_claim=AsyncMock()),
            ) as reminder_service:
            await _cleanup_failed_reminder(
                state=state,
                user_id=42,
                reminder_claimed=True,
                claim=ReminderClaim(42, reminder_date, previous_date),
                reminder_service=reminder_service.return_value,
            )

        state.clear.assert_awaited_once_with()
        reminder_service.return_value.release_claim.assert_awaited_once()

    async def test_cleanup_does_not_touch_unclaimed_reminder(self):
        """Проверяет, что незахваченное напоминание не очищает FSM."""

        state = SimpleNamespace(clear=AsyncMock())

        with patch(
                "backend.bot.reminders.ReminderApplicationService",
                return_value=SimpleNamespace(release_claim=AsyncMock()),
            ) as reminder_service:
            await _cleanup_failed_reminder(
                state=state,
                user_id=42,
                reminder_claimed=False,
                claim=None,
                reminder_service=reminder_service.return_value,
            )

        state.clear.assert_not_awaited()
        reminder_service.return_value.release_claim.assert_not_awaited()

    async def test_clear_state_does_not_clear_when_claim_is_absent(self):
        """Проверяет условие защиты очистки FSM по признаку claim."""

        state = SimpleNamespace(clear=AsyncMock())

        await _clear_reminder_state(
            state=state,
            user_id=42,
            reminder_claimed=False,
        )

        state.clear.assert_not_awaited()


class ReminderProcessCharacterizationTests(unittest.IsolatedAsyncioTestCase):
    async def test_due_user_is_claimed_before_telegram_send(self):
        """Фиксирует claim, подготовку FSM и отправку due-напоминания."""

        reminder_date = datetime(2026, 12, 20, tzinfo=timezone.utc).date()
        state = SimpleNamespace(
            get_state=AsyncMock(side_effect=[None, None]),
            set_state=AsyncMock(),
            update_data=AsyncMock(),
        )
        bot = SimpleNamespace(send_message=AsyncMock())
        dispatcher = SimpleNamespace(
            fsm=SimpleNamespace(
                get_context=MagicMock(return_value=state),
            ),
        )
        statement = MagicMock()
        statement.where.return_value = statement
        statement.with_for_update.return_value = statement
        reminder_service = SimpleNamespace(
            get_candidate_ids=AsyncMock(return_value=[42]),
            claim=AsyncMock(
                return_value=ReminderClaim(42, reminder_date, None),
            ),
            release_claim=AsyncMock(),
            disable_notifications=AsyncMock(),
        )

        with (
            patch(
                "backend.bot.reminders.ReminderApplicationService",
                return_value=reminder_service,
            ),
            patch("backend.bot.reminders.get_sleep_start_kb", return_value="kb"),
            patch("backend.bot.reminders.text", return_value="reminder text"),
            patch(
                "backend.bot.reminders.SleepRecordStates.sleep_start",
                "sleep_start",
            ),
        ):
            await process_reminders(bot, dispatcher)

        reminder_service.get_candidate_ids.assert_awaited_once_with()
        reminder_service.claim.assert_awaited_once()
        state.set_state.assert_awaited_once_with("sleep_start")
        state.update_data.assert_awaited_once_with(
            record_date=reminder_date.isoformat(),
            edit_mode=False,
        )
        bot.send_message.assert_awaited_once_with(
            chat_id=42,
            text="reminder text",
            reply_markup="kb",
        )

    async def test_active_fsm_skips_user_before_db_claim(self):
        """Фиксирует пропуск пользователя с уже активным FSM-сценарием."""

        state = SimpleNamespace(get_state=AsyncMock(return_value="sleep_start"))
        dispatcher = SimpleNamespace(
            fsm=SimpleNamespace(
                get_context=MagicMock(return_value=state),
            ),
        )
        reminder_service = SimpleNamespace(get_candidate_ids=AsyncMock(return_value=[42]))
        bot = SimpleNamespace(send_message=AsyncMock())
        with (
            patch(
                "backend.bot.reminders.ReminderApplicationService",
                return_value=reminder_service,
            ),
        ):
            await process_reminders(bot, dispatcher)

        state.get_state.assert_awaited_once_with()
        reminder_service.get_candidate_ids.assert_awaited_once_with()
        bot.send_message.assert_not_awaited()

    async def test_telegram_failure_clears_state_and_releases_claim(self):
        """Проверяет cleanup при обычной ошибке Telegram API."""

        reminder_date = datetime(2026, 12, 20, tzinfo=timezone.utc).date()
        state = SimpleNamespace(
            get_state=AsyncMock(side_effect=[None, None]),
            set_state=AsyncMock(),
            update_data=AsyncMock(),
            clear=AsyncMock(),
        )
        dispatcher = SimpleNamespace(
            fsm=SimpleNamespace(get_context=MagicMock(return_value=state)),
        )
        bot = SimpleNamespace(
            send_message=AsyncMock(
                side_effect=TelegramBadRequest(GetChat(chat_id=1), "message is too long"),
            ),
        )
        reminder_service = SimpleNamespace(
            get_candidate_ids=AsyncMock(return_value=[42]),
            claim=AsyncMock(return_value=ReminderClaim(42, reminder_date, None)),
            release_claim=AsyncMock(),
            disable_notifications=AsyncMock(),
        )

        with (
            patch("backend.bot.reminders.ReminderApplicationService", return_value=reminder_service),
            patch("backend.bot.reminders.get_sleep_start_kb", return_value="kb"),
        ):
            await process_reminders(bot, dispatcher)

        state.clear.assert_awaited_once_with()
        reminder_service.release_claim.assert_awaited_once()
        reminder_service.disable_notifications.assert_not_awaited()

    async def test_unreachable_chat_disables_notifications(self):
        """Проверяет сохранённую политику для недоступного Telegram-чата."""

        reminder_date = datetime(2026, 12, 20, tzinfo=timezone.utc).date()
        state = SimpleNamespace(
            get_state=AsyncMock(side_effect=[None, None]),
            set_state=AsyncMock(),
            update_data=AsyncMock(),
            clear=AsyncMock(),
        )
        dispatcher = SimpleNamespace(
            fsm=SimpleNamespace(get_context=MagicMock(return_value=state)),
        )
        bot = SimpleNamespace(
            send_message=AsyncMock(
                side_effect=TelegramForbiddenError(GetChat(chat_id=1), "bot was blocked"),
            ),
        )
        reminder_service = SimpleNamespace(
            get_candidate_ids=AsyncMock(return_value=[42]),
            claim=AsyncMock(return_value=ReminderClaim(42, reminder_date, None)),
            release_claim=AsyncMock(),
            disable_notifications=AsyncMock(),
        )

        with (
            patch("backend.bot.reminders.ReminderApplicationService", return_value=reminder_service),
            patch("backend.bot.reminders.get_sleep_start_kb", return_value="kb"),
        ):
            await process_reminders(bot, dispatcher)

        reminder_service.disable_notifications.assert_awaited_once_with(42)
        reminder_service.release_claim.assert_not_awaited()
        state.clear.assert_awaited_once_with()
