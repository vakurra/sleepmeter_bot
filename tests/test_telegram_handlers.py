import unittest
from datetime import date, time
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from backend.application.statistics import SleepRecordData, StatisticsResult
from backend.bot.handlers.statistics import send_statistics
from backend.bot.states import FeedbackStates, SleepRecordStates
from backend.bot.handlers.admin.ads import ad_callback
from backend.bot.handlers.admin.users import show_users_page
from backend.bot.handlers.feedback import cancel_feedback, start_feedback, start_feedback_reply
from backend.bot.handlers.faq import show_faq
from backend.bot.handlers.channel import show_channel
from backend.bot.handlers.sleep import manual_sleep_start
from backend.bot.services.text import TextService
from backend.domain.statistics import SleepStatisticsSummary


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
    async def test_blog_sends_channel_link(self) -> None:
        """Проверяет приглашение в канал из кнопки «Блог»."""

        message = SimpleNamespace(answer=AsyncMock())

        await show_channel(message, TextService())

        message.answer.assert_awaited_once()
        keyboard = message.answer.await_args.kwargs["reply_markup"]
        button = keyboard.inline_keyboard[0][0]
        self.assertEqual(button.url, "https://t.me/sleepmeter")

    async def test_faq_sends_instruction_rich_message(self) -> None:
        """Проверяет ответ FAQ с заголовком, divider и инструкциями."""

        message = SimpleNamespace(answer_rich=AsyncMock())

        await show_faq(message, TextService())

        rich_message = message.answer_rich.await_args.args[0]
        self.assertEqual(rich_message.blocks[1].type, "divider")
        self.assertGreaterEqual(len(rich_message.blocks), 3)

    async def test_successful_payment_notifies_admin(self) -> None:
        """Проверяет уведомление администратора после успешного доната."""

        message = SimpleNamespace(
            from_user=SimpleNamespace(
                id=42,
                full_name="Иван",
                username="ivan",
            ),
            successful_payment=SimpleNamespace(
                total_amount=50,
                currency="XTR",
                telegram_payment_charge_id="charge-123",
            ),
            bot=SimpleNamespace(send_message=AsyncMock()),
            answer=AsyncMock(),
        )
        admin_service = SimpleNamespace(get_admin_ids=AsyncMock(return_value=[7]))

        with patch(
            "backend.bot.handlers.settings.AdminApplicationService",
            return_value=admin_service,
        ):
            from backend.bot.handlers.settings import successful_payment

            await successful_payment(message, TextService())

        message.bot.send_message.assert_awaited_once()
        self.assertIn("50 XTR", message.bot.send_message.await_args.kwargs["text"])
        message.answer.assert_awaited_once()

    @staticmethod
    def empty_statistics() -> StatisticsResult:
        """Возвращает пустой результат статистики для handler-теста."""

        return StatisticsResult(
            period_days=7,
            summary=SleepStatisticsSummary(
                filled_days=0,
                total_duration=0,
                average_duration=None,
                average_rating=None,
            ),
            records=(),
        )

    async def test_statistics_sends_two_closed_period_sections(self) -> None:
        """Проверяет единое сообщение при отсутствии записей за оба периода."""

        service = SimpleNamespace(
            get=AsyncMock(
                side_effect=[self.empty_statistics(), self.empty_statistics()],
            ),
            get_all=AsyncMock(return_value=self.empty_statistics()),
        )
        message = SimpleNamespace(
            from_user=SimpleNamespace(id=42),
            chat=SimpleNamespace(id=42),
            bot=AsyncMock(),
        )

        with patch(
            "backend.bot.handlers.statistics.StatisticsApplicationService",
            return_value=service,
        ):
            await send_statistics(message, TextService())

        service.get.assert_any_await(user_id=42, days=7)
        service.get.assert_any_await(user_id=42, days=30)
        rich_message = message.bot.await_args.args[0].rich_message
        details = [block for block in rich_message.blocks if block.type == "details"]
        self.assertEqual(len(details), 2)
        self.assertTrue(all(not block.is_open for block in details))

    async def test_statistics_keeps_month_records_when_week_is_empty(self) -> None:
        """Проверяет независимое отображение месяца при пустой неделе."""

        month_result = StatisticsResult(
            period_days=30,
            summary=SleepStatisticsSummary(
                filled_days=1,
                total_duration=480,
                average_duration=480,
                average_rating=5,
            ),
            records=(
                SleepRecordData(
                    record_date=date(2026, 12, 20),
                    sleep_start=time(23, 0),
                    sleep_end=time(7, 0),
                    sleep_duration=480,
                    sleep_rating=5,
                ),
            ),
        )
        service = SimpleNamespace(
            get=AsyncMock(side_effect=[self.empty_statistics(), month_result]),
            get_all=AsyncMock(return_value=month_result),
        )
        message = SimpleNamespace(
            from_user=SimpleNamespace(id=42),
            chat=SimpleNamespace(id=42),
            bot=AsyncMock(),
        )

        with patch(
            "backend.bot.handlers.statistics.StatisticsApplicationService",
            return_value=service,
        ):
            await send_statistics(message, TextService())

        rich_message = message.bot.await_args.args[0].rich_message
        details = [block for block in rich_message.blocks if block.type == "details"]
        self.assertEqual(len(details), 2)
        self.assertEqual(len(details[0].blocks[0].cells), 1)
        self.assertGreater(len(details[1].blocks[0].cells), 1)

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

