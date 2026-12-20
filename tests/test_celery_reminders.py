import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from backend.tasks.reminders import process_reminders_task


class CeleryReminderLockTests(unittest.IsolatedAsyncioTestCase):
    @staticmethod
    def _redis(lock):
        """Создаёт mock Redis с заданным lock."""

        redis = MagicMock()
        redis.lock.return_value = lock
        redis.aclose = AsyncMock()
        return redis

    async def test_busy_lock_skips_processing_and_closes_redis(self):
        """Проверяет пропуск запуска при занятом глобальном lock."""

        lock = SimpleNamespace(
            acquire=AsyncMock(return_value=False),
            release=AsyncMock(),
        )
        redis = self._redis(lock)

        with (
            patch(
                "backend.tasks.reminders.Redis",
                return_value=redis,
            ),
            patch(
                "backend.tasks.reminders.process_reminders",
                new_callable=AsyncMock,
            ) as process_reminders,
        ):
            await process_reminders_task()

        lock.acquire.assert_awaited_once_with()
        redis.lock.assert_called_once_with(
            "sleepmeter:celery:reminders:lock",
            timeout=300,
            blocking=False,
        )
        lock.release.assert_not_awaited()
        redis.aclose.assert_awaited_once_with()
        process_reminders.assert_not_awaited()

    async def test_claimed_lock_releases_resources_after_processing(self):
        """Проверяет освобождение ресурсов после успешной обработки."""

        lock = SimpleNamespace(
            acquire=AsyncMock(return_value=True),
            release=AsyncMock(),
        )
        redis = self._redis(lock)
        bot = SimpleNamespace(session=SimpleNamespace(close=AsyncMock()))
        dispatcher = object()

        with (
            patch(
                "backend.tasks.reminders.Redis",
                return_value=redis,
            ),
            patch(
                "backend.tasks.reminders.RedisStorage",
                return_value=object(),
            ),
            patch(
                "backend.tasks.reminders.Bot",
                return_value=bot,
            ),
            patch(
                "backend.tasks.reminders.Dispatcher",
                return_value=dispatcher,
            ),
            patch(
                "backend.tasks.reminders.process_reminders",
                new_callable=AsyncMock,
            ) as process_reminders,
        ):
            await process_reminders_task()

        process_reminders.assert_awaited_once_with(bot, dispatcher)
        bot.session.close.assert_awaited_once_with()
        lock.release.assert_awaited_once_with()
        redis.aclose.assert_awaited_once_with()

    async def test_claimed_lock_releases_resources_after_processing_error(self):
        """Проверяет освобождение lock и клиента после ошибки worker."""

        lock = SimpleNamespace(
            acquire=AsyncMock(return_value=True),
            release=AsyncMock(),
        )
        redis = self._redis(lock)
        bot = SimpleNamespace(session=SimpleNamespace(close=AsyncMock()))

        with (
            patch(
                "backend.tasks.reminders.Redis",
                return_value=redis,
            ),
            patch(
                "backend.tasks.reminders.RedisStorage",
                return_value=object(),
            ),
            patch(
                "backend.tasks.reminders.Bot",
                return_value=bot,
            ),
            patch(
                "backend.tasks.reminders.Dispatcher",
                return_value=object(),
            ),
            patch(
                "backend.tasks.reminders.process_reminders",
                new_callable=AsyncMock,
                side_effect=RuntimeError("local test failure"),
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "local test failure"):
                await process_reminders_task()

        bot.session.close.assert_awaited_once_with()
        lock.release.assert_awaited_once_with()
        redis.aclose.assert_awaited_once_with()
