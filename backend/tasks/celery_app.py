from celery import Celery
from celery.schedules import crontab

from backend.config.settings import CELERY_BROKER_URL, CELERY_RESULT_BACKEND


celery_app = Celery(
    "sleepmeter",
    broker=CELERY_BROKER_URL,
    backend=CELERY_RESULT_BACKEND,
    include=["backend.tasks.celery_tasks.reminders"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_ignore_result=False,
    result_expires=3600,
    beat_schedule={
        "process-reminders-every-minute": {
            "task": "celery_app.tasks.reminders.process_reminders",
            "schedule": crontab(minute="*"),
        },
    },
)
