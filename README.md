# Sleepmeter

## О проекте

Somnus — бесплатный Telegram-бот для ведения дневника сна. Помогает записывать время засыпания и пробуждения, оценивать качество сна, получать напоминания и анализировать статистику сна. Не требует установки отдельного приложения, смарт-часов или платной подписки. Первоначальная настройка занимает несколько шагов прямо в Telegram.

Приложение состоит из двух пользовательских интерфейсов:

- Telegram-бота с пошаговым сценарием записи сна, настройками и статистикой;
- Telegram Mini App — веб-интерфейса для просмотра графиков и изменения профиля.

## Ссылка на бот

`https://t.me/sleepmeter_bot`

## Кому подойдёт Somnus

Somnus подойдёт тем, кто хочет:

- Вести дневник сна и регулярно записывать время засыпания и пробуждения.
- Следить за продолжительностью сна и изменениями режима.
- Отслеживать субъективное качество сна.
- Выработать привычку регулярно фиксировать данные о сне.
- Получать ежедневные напоминания о необходимости внести запись.
- Вести статистику сна без установки отдельного мобильного приложения.

Бот также может быть удобен тем, кому рекомендовано вести дневник сна и фиксировать продолжительность и качество ночного отдыха.

## Скриншоты

<table align="center">
  <tr>
    <td style="padding: 0 8px;">
      <img src="assets/screenshots/menu.jpg" width="250">
    </td>
    <td style="padding: 0 8px;">
      <img src="assets/screenshots/reminder_time.jpg" width="250">
    </td>
    <td style="padding: 0 8px;">
      <img src="assets/screenshots/web.jpg" width="250">
    </td>
  </tr>
  <tr>
    <td align="center">Главное меню</td>
    <td align="center">Напоминания</td>
    <td align="center">Web-интерфейс</td>
  </tr>
</table>

## Возможности

### Пользовательские сценарии

- Запуск бота и регистрация `/start`;
- выбор часового пояса и времени ежедневного напоминания;
- добавление записи за сегодня или за выбранную дату;
- ввод времени сна через кнопки или вручную;
- оценка качества сна по шкале от 1 до 5;
- редактирование уже созданной записи;
- отмена текущего сценария ввода.
- просмотр статистики сна за выбранный период

### Дневник сна

В записи сохраняются дата, время начала сна, время пробуждения, рассчитанная продолжительность сна и оценка качества. Для сна, переходящего через полночь, продолжительность рассчитывается с учётом следующего дня.

### Профиль и настройки

Пользователь может изменить:

- часовой пояс относительно UTC;
- время ежедневного напоминания;
- включение и отключение напоминаний.

Настройки доступны в Telegram-боте и через Mini App.

### Статистика и графики

Бот и Mini App показывают статистику по неделям или месяцам:

- количество заполненных дней;
- среднюю продолжительность сна;
- среднюю оценку качества сна;
- записи за выбранный период.

В Mini App записи отображаются в виде графиков.

### Напоминания

Ежедневные напоминания отправляются с учётом часового пояса пользователя. Их обработка выполняется фоновой задачей Celery, которая запускается Celery Beat раз в минуту.

Если Telegram сообщает, что чат недоступен, напоминания для пользователя автоматически отключаются.

### Обратная связь

Пользователь может отправить сообщение через раздел «Обратная связь». Администратор получает сообщение и может ответить пользователю из административного интерфейса бота.

### Административные возможности

Для пользователя с правами администратора реализованы просмотр пользователей, просмотр пользователей с записями, фильтр недавно зарегистрированных пользователей, а также управление рекламными кампаниями и обработка ответов на сообщения обратной связи.

## Технологический стек

### Backend

- Python 3.12;
- aiogram для Telegram-бота;
- FastAPI для HTTP API и раздачи Mini App;
- Pydantic для валидации входных данных и схем ответов;
- SQLAlchemy с асинхронным драйвером `asyncpg`;
- Alembic для миграций схемы базы данных;
- `fluent.runtime` для локализации сообщений бота.

### Frontend

- React;
- TypeScript в режиме `strict`;
- Vite;
- Chart.js для графиков;
- CSS Modules и CSS-переменные дизайн-токенов.

### База данных и ORM

- PostgreSQL;
- SQLAlchemy ORM;
- `asyncpg` для работы приложения с PostgreSQL;
- `psycopg` для выполнения Alembic-миграций.

### Очереди и фоновые задачи

- Celery Worker выполняет фоновые задачи;
- Celery Beat планирует обработку напоминаний раз в минуту;
- RabbitMQ используется как broker Celery;
- Redis используется для FSM aiogram и как backend результатов Celery. В конфигурации применяются разные logical database Redis: по умолчанию DB 0 для FSM и DB 1 для Celery.

### Инфраструктура

- Docker и Docker Compose;
- `watchfiles` перезапускает Telegram-бота и FastAPI при изменении Python-кода в dev-окружении;
- Node.js-контейнер собирает frontend в режиме наблюдения за изменениями;
- Nginx и внешний reverse proxy в текущей конфигурации проекта не используются.


## Архитектура

```text
Пользователь
    │
    ├── Telegram ──> aiogram Bot ──> PostgreSQL
    │                    │             ▲
    │                    └── FSM ──> Redis (DB 0)
    │
    └── Telegram Mini App ──> FastAPI ──> PostgreSQL
                              │
                              └── web/static (собранный React frontend)

Celery Beat ──> RabbitMQ ──> Celery Worker ──> Telegram Bot API
                                      │
                                      ├── PostgreSQL
                                      └── Redis (DB 1 — backend результатов)
```

### Основные компоненты

- **Telegram-бот** принимает сообщения и callback-запросы, запускает FSM-сценарии, сохраняет записи сна и настройки пользователя.
- **Redis FSM** хранит состояние пошаговых сценариев aiogram между сообщениями пользователя.
- **FastAPI** проверяет `Telegram Mini App initData`, отдаёт данные профиля и статистики, принимает изменения профиля и раздаёт собранный frontend.
- **React Mini App** обращается к FastAPI, отображает профиль, настройки, статистику и графики.
- **PostgreSQL** хранит пользователей, записи сна и рекламные кампании.
- **Celery Beat и Worker** отделяют планирование и выполнение ежедневных напоминаний от процесса Telegram-бота.
- **RabbitMQ** передаёт задачи Celery Worker.


### Требования

- Docker;
- Docker Compose с поддержкой `docker compose`;
- Telegram-бот и его token;
- локальный файл `.env` с параметрами подключения к PostgreSQL, RabbitMQ и Redis.

## Конфигурация

| Переменная | Назначение | Обязательность | Значение по умолчанию |
|---|---|---:|---|
| `BOT_TOKEN` | Token Telegram-бота | да | — |
| `OWNER_ID` | Legacy-переменная окружения, не используемая для authorization | да | — |
| `DB_HOST` | Host PostgreSQL | да | — |
| `DB_PORT` | Port PostgreSQL | да | — |
| `DB_USER` | Пользователь PostgreSQL | да | — |
| `DB_PASSWORD` | Пароль PostgreSQL | да | — |
| `DB_NAME` | Имя базы данных PostgreSQL | да | — |
| `RABBITMQ_HOST` | Host RabbitMQ | нет | `rabbitmq` |
| `RABBITMQ_USER` | Пользователь RabbitMQ | да | — |
| `RABBITMQ_PASSWORD` | Пароль RabbitMQ | да | — |
| `REDIS_HOST` | Host Redis | нет | `redis` |
| `REDIS_PORT` | Port Redis | нет | `6379` |
| `CELERY_REDIS_DB` | Logical database Redis для результатов Celery | нет | `1` |


### Запуск через Docker Compose

```bash
docker compose -f docker-compose.dev.yaml up -d --build
```

Dev Compose запускает PostgreSQL, Redis, RabbitMQ, Telegram-бота, FastAPI, Celery Worker, Celery Beat и frontend-сборку. FastAPI доступен на `http://localhost:8000`. RabbitMQ Management UI пробрасывается на `http://localhost:15672`.

### Миграции базы данных

В репозитории есть Alembic-миграции. Compose не запускает их автоматически, поэтому перед первым использованием новой базы данных примените миграции:

```bash
docker compose -f docker-compose.dev.yaml exec web alembic upgrade head
```

После изменения схемы проверять состояние можно командой:

```bash
docker compose -f docker-compose.dev.yaml exec web alembic current
```

### Проверка работоспособности

Проверка FastAPI:

```bash
curl http://localhost:8000/api/health
```

Ожидаемый ответ:

```json
{"status":"ok"}
```

Проверка backend-тестов:

```bash
docker compose -f docker-compose.dev.yaml --profile test run --rm backend_tests
```

Integration-проверки с локальными PostgreSQL, Redis и RabbitMQ:

```bash
docker compose -f docker-compose.dev.yaml --profile test run --rm \
  -e RUN_INTEGRATION_TESTS=1 backend_tests
```

Проверка frontend:

```bash
docker run --rm -v "$PWD:/workspace" -w /workspace/frontend node:24-alpine \
  sh -c 'npm ci && npm run typecheck && npm run build'
```

Readiness FastAPI:

```bash
curl http://localhost:8000/api/health/ready
```

Сервисы и их состояние можно посмотреть так:

```bash
docker compose -f docker-compose.dev.yaml ps
```
