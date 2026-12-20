from collections.abc import Callable
from types import TracebackType

from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.session import SessionLocal
from backend.db.repositories.ad import AdRepository
from backend.db.repositories.sleep import SleepRecordRepository
from backend.db.repositories.user import UserRepository


class UnitOfWork:
    """Управляет одной сессией и явной транзакцией прикладного сценария."""

    def __init__(
        self,
        session_factory: Callable[[], AsyncSession] = SessionLocal,
    ) -> None:
        self._session_factory = session_factory
        self._session_context = None
        self.session: AsyncSession | None = None
        self.users: UserRepository
        self.sleep_records: SleepRecordRepository
        self.ads: AdRepository

    async def __aenter__(self) -> "UnitOfWork":
        """Открывает сессию и создаёт репозитории текущей транзакции."""

        self._session_context = self._session_factory()
        self.session = await self._session_context.__aenter__()
        self.users = UserRepository(self.session)
        self.sleep_records = SleepRecordRepository(self.session)
        self.ads = AdRepository(self.session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Откатывает незавершённую ошибочную транзакцию и закрывает сессию."""

        if exc_type is not None:
            await self.rollback()

        await self._session_context.__aexit__(exc_type, exc_value, traceback)

    async def commit(self) -> None:
        """Фиксирует транзакцию по явному запросу use case."""

        if self.session is None:
            raise RuntimeError("UnitOfWork не открыт")
        await self.session.commit()

    async def rollback(self) -> None:
        """Откатывает текущую транзакцию по явному запросу или ошибке."""

        if self.session is None:
            return
        await self.session.rollback()
