from urllib.parse import quote

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.config.settings import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER


# Строка подключения к PostGRE через асинхронный драйвер.
DATABASE_URL = (
    "postgresql+asyncpg://"
    f"{quote(DB_USER, safe='')}:{quote(DB_PASSWORD, safe='')}"
    f"@{DB_HOST}:{DB_PORT}/{quote(DB_NAME, safe='')}"
)

# Асинхронный движок SQLAlchemy.
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
)

# Фабрика для создания независимых асинхронных сессий.
SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
