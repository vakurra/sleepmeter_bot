import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from backend.bot.states import FeedbackStates, SleepRecordStates
from backend.bot.handlers.admin.ads import ad_callback
from backend.bot.handlers.admin.users import show_users_page
from backend.bot.handlers.feedback import cancel_feedback, start_feedback, start_feedback_reply
from backend.bot.handlers.sleep import manual_sleep_start


class FakeState:
    """Минимальный FSM double для проверки переходов Telegram adapter."""

    def __init__(self) -> None:
        self.state = None
        self.cleared = False
        self.data = {}

    async def set_state(self, state) -> None:
        """Сохраняет установленное FSM-состояние."""

        self.state = state

    async def clear(self) -> None:
        """Фиксирует очистку FSM."""

        self.cleared = True

    async def update_data(self, **data) -> None:
        """Сохраняет данные FSM."""

        self.data.update(data)


class FakeText:
    """Минимальный text provider для handler tests."""

    def __call__(self, key: str, **kwargs: object) -> str:
        """Возвращает ключ сообщения для проверки вызова adapter."""

        return key


class TelegramHandlerTests(unittest.IsolatedAsyncioTestCase):
    async def test_feedback_start_enters_message_state(self) -> None:
        """Проверяет переход начала feedback flow в message state."""

        state = FakeState()
        message = SimpleNamespace(answer=AsyncMock())

        await start_feedback(message, state, FakeText())

        self.assertEqual(state.state, FeedbackStates.message)
        message.answer.assert_awaited_once()

    async def test_feedback_cancel_clears_state(self) -> None:
        """Проверяет cancel переход и ответ callback."""

        state = FakeState()
        call = SimpleNamespace(
            message=SimpleNamespace(edit_text=AsyncMock()),
            answer=AsyncMock(),
        )

        await cancel_feedback(call, state, FakeText())

        self.assertTrue(state.cleared)
        call.message.edit_text.assert_awaited_once_with("feedback-cancelled")
        call.answer.assert_awaited_once()

    async def test_sleep_manual_start_enters_manual_state(self) -> None:
        """Проверяет переход sleep flow к ручному вводу времени."""

        state = FakeState()
        call = SimpleNamespace(
            message=SimpleNamespace(edit_text=AsyncMock()),
            answer=AsyncMock(),
        )

        await manual_sleep_start(call, state, FakeText())

        self.assertEqual(state.state, SleepRecordStates.sleep_start_manual)
        call.message.edit_text.assert_awaited_once_with("sleep-record-start-manual")
        call.answer.assert_awaited_once()

    async def test_invalid_admin_users_callback_is_ignored(self) -> None:
        """Проверяет безопасную обработку malformed pagination callback."""

        call = SimpleNamespace(data="admin_users_page:broken:not-a-number", answer=AsyncMock())

        await show_users_page(call, FakeText())

        call.answer.assert_awaited_once_with()

    async def test_invalid_ad_callback_is_ignored(self) -> None:
        """Проверяет безопасную обработку malformed ad callback."""

        call = SimpleNamespace(data="ad_not-an-id", answer=AsyncMock())

        await ad_callback(call, FakeText())

        call.answer.assert_awaited_once_with()

    async def test_stale_feedback_reply_is_ignored(self) -> None:
        """Проверяет безопасную обработку stale feedback callback."""

        state = FakeState()
        call = SimpleNamespace(data="feedback_reply:bad", answer=AsyncMock())

        await start_feedback_reply(call, state, FakeText())

        call.answer.assert_awaited_once_with()
        self.assertIsNone(state.state)

