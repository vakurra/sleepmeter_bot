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

    def test_details_uses_russian_summary_and_closed_state(self) -> None:
        """Создает сворачиваемый Rich Block с русским заголовком."""

        text = TextService()
        details = text.details(
            "statistics-week-table-title",
            [text.paragraph("statistics-title")],
        )

        self.assertIn("Записи за последнюю неделю", str(details.summary))
        self.assertFalse(details.is_open)

    def test_marked_text_pattern_is_supported(self) -> None:
        """Преобразует текст между == в RichTextMarked."""

        blocks = TextService().rich_text("==выделенный текст==")

        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0].type, "marked")
