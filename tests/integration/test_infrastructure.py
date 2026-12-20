import os
import unittest
from uuid import uuid4


INTEGRATION_ENABLED = os.getenv("RUN_INTEGRATION_TESTS") == "1"


@unittest.skipUnless(
    INTEGRATION_ENABLED,
    "Set RUN_INTEGRATION_TESTS=1 to run dev infrastructure tests",
)
class InfrastructureIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_postgres_connection(self):
        from sqlalchemy import text

        from backend.db.session import engine

        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT 1"))

        self.assertEqual(result.scalar_one(), 1)
        await engine.dispose()

    async def test_redis_fsm_round_trip(self):
        from aiogram.fsm.storage.base import StorageKey
        from aiogram.fsm.storage.redis import RedisStorage
        from redis.asyncio import Redis

        redis = Redis(host=os.getenv("REDIS_HOST", "redis"), port=6379)
        storage = RedisStorage(redis=redis)
        key = StorageKey(
            bot_id=f"integration-{uuid4().hex}",
            chat_id=900000003,
            user_id=900000003,
        )

        try:
            await storage.set_state(key, "integration:test")
            await storage.set_data(
                key,
                {"record_date": "2026-12-20", "edit_mode": False},
            )

            self.assertEqual(
                await storage.get_state(key),
                "integration:test",
            )
            self.assertEqual(
                await storage.get_data(key),
                {"record_date": "2026-12-20", "edit_mode": False},
            )
        finally:
            state_key = storage.key_builder.build(key, "state")
            data_key = storage.key_builder.build(key, "data")
            await redis.delete(state_key, data_key)
            await storage.close()
            await redis.aclose()

    async def test_celery_registration_and_connections(self):
        from backend.tasks.celery_app import celery_app
        from backend.tasks.celery_tasks import reminders as reminders_task

        self.assertIsNotNone(reminders_task.process_reminders)

        task_name = "celery_app.tasks.reminders.process_reminders"

        self.assertIn(task_name, celery_app.tasks)
        self.assertIn(
            "process-reminders-every-minute",
            celery_app.conf.beat_schedule,
        )

        with celery_app.connection_for_read() as connection:
            connection.ensure_connection(max_retries=1)

        backend = celery_app.backend
        backend.client.ping()
