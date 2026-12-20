import os
from urllib.parse import quote
from dotenv import load_dotenv

load_dotenv()


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Обязательная переменная окружения {name} не задана")
    return value


def _int_env(name: str, *, default: int | None = None) -> int:
    raw_value = os.getenv(name)
    if raw_value is None and default is not None:
        return default
    if raw_value is None:
        raise RuntimeError(f"Обязательная переменная окружения {name} не задана")
    try:
        return int(raw_value)
    except ValueError as error:
        raise RuntimeError(
            f"Переменная окружения {name} должна быть целым числом"
        ) from error


# Бот
BOT_TOKEN = _required("BOT_TOKEN")
OWNER_ID = _int_env("OWNER_ID")

# PostgreSQL
DB_HOST = _required("DB_HOST")
DB_PORT = _required("DB_PORT")
DB_USER = _required("DB_USER")
DB_PASSWORD = _required("DB_PASSWORD")
DB_NAME = _required("DB_NAME")

# RabbitMQ
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_USER = _required("RABBITMQ_USER")
RABBITMQ_PASSWORD = _required("RABBITMQ_PASSWORD")

# Redis
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = _int_env("REDIS_PORT", default=6379)

# Celery. Redis DB 0 оставлен для FSM aiogram, DB 1 используется Celery.
CELERY_REDIS_DB = _int_env("CELERY_REDIS_DB", default=1)
CELERY_BROKER_URL = (
    f"amqp://{quote(RABBITMQ_USER or '', safe='')}"
    f":{quote(RABBITMQ_PASSWORD or '', safe='')}"
    f"@{RABBITMQ_HOST}:5672//"
)
CELERY_RESULT_BACKEND = (
    f"redis://{REDIS_HOST}:{REDIS_PORT}/{CELERY_REDIS_DB}"
)
