import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from backend.db.models import UserRole
from backend.bot.handlers.admin.ads import escape_table_value
from backend.bot.handlers.admin.users import paginate_users
from backend.bot.middlewares.admin import AdminMiddleware


class AdminAuthorizationTests(unittest.IsolatedAsyncioTestCase):
    async def test_admin_role_is_allowed(self) -> None:
        """Проверяет пропуск роли ADMIN через DB policy adapter."""

        middleware = AdminMiddleware()
        handler = AsyncMock(return_value="handled")
        event = SimpleNamespace()

        with patch(
            "backend.bot.middlewares.admin.AuthorizationApplicationService",
        ) as service_class:
            service_class.return_value.is_admin = AsyncMock(return_value=True)
            result = await middleware(handler, event, {"event_from_user": SimpleNamespace(id=1)})

        self.assertEqual(result, "handled")
        handler.assert_awaited_once_with(event, {"event_from_user": SimpleNamespace(id=1)})

    async def test_user_role_is_denied(self) -> None:
        """Проверяет запрет USER/не-admin через DB policy adapter."""

        middleware = AdminMiddleware()
        handler = AsyncMock()

        with patch(
            "backend.bot.middlewares.admin.AuthorizationApplicationService",
        ) as service_class:
            service_class.return_value.is_admin = AsyncMock(return_value=False)
            result = await middleware(
                handler,
                SimpleNamespace(),
                {"event_from_user": SimpleNamespace(id=2)},
            )

        self.assertIsNone(result)
        handler.assert_not_awaited()

    def test_role_values_keep_admin_and_non_admin_distinction(self) -> None:
        """Проверяет, что введённая USER роль не меняет legacy DEFAULT."""

        self.assertEqual(UserRole.ADMIN.value, "admin")
        self.assertEqual(UserRole.USER.value, "user")
        self.assertEqual(UserRole.DEFAULT.value, "default")

    def test_pagination_clamps_boundaries(self) -> None:
        """Проверяет текущую семантику первой и последней страницы."""

        users = list(range(26))

        first, page, total_pages, total = paginate_users(users, 0)
        self.assertEqual(first, list(range(25)))
        self.assertEqual((page, total_pages, total), (1, 2, 26))

        last, page, total_pages, total = paginate_users(users, 99)
        self.assertEqual(last, [25])
        self.assertEqual((page, total_pages, total), (2, 2, 26))

    def test_ads_table_escapes_separator(self) -> None:
        """Проверяет защиту Rich Message table от разделителя в данных."""

        self.assertEqual(escape_table_value("campaign|name"), "campaign¦name")
        self.assertEqual(escape_table_value("safe"), "safe")

