import asyncio
import logging

from backend.tasks.reminders import process_reminders_task
from backend.tasks.celery_app import celery_app


logger = logging.getLogger(__name__)
_event_loop = asyncio.new_event_loop()


@celery_app.task(name="celery_app.tasks.reminders.process_reminders")
def process_reminders() -> None:
    """Запускает task adapter напоминаний в Celery worker."""

    try:
        _event_loop.run_until_complete(process_reminders_task())
    except Exception:
        logger.exception("Ошибка Celery-задачи напоминаний")
        raise
