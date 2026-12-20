import os
import unittest
from pathlib import Path

from backend.bot.services.text import TextService


class LocalizationTests(unittest.TestCase):
    """Проверяет загрузку русских Fluent-ресурсов независимо от cwd."""

    def test_russian_translation_is_loaded_from_project_root(self) -> None:
        """Возвращает перевод, а не Fluent-ключ, из любой рабочей директории."""

        previous_cwd = Path.cwd()
        try:
            os.chdir("/")
            message = TextService()(
                "start-return",
                hi="👋",
                name="Вадим",
            )
        finally:
            os.chdir(previous_cwd)

        self.assertIn("С возвращением", message)
        self.assertIn("Вадим", message)
        self.assertNotEqual(message, "start-return")
