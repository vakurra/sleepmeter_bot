from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.models import Ad


class AdRepository:
    """Репозиторий рекламных кампаний."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, ad_id: int) -> Ad | None:
        """Возвращает кампанию по ID."""

        return await self.session.scalar(select(Ad).where(Ad.id == ad_id))

    async def get_by_campaign_name(self, campaign_name: str) -> Ad | None:
        """Возвращает кампанию по названию."""

        return await self.session.scalar(
            select(Ad).where(Ad.campaign_name == campaign_name),
        )

    async def get_all(self) -> list[Ad]:
        """Возвращает все кампании по дате создания."""

        result = await self.session.scalars(
            select(Ad).order_by(Ad.created_at.desc()),
        )
        return list(result.all())

    async def create(self, campaign_name: str, description: str) -> Ad:
        """Добавляет кампанию в текущую транзакцию."""

        ad = Ad(campaign_name=campaign_name, description=description)
        self.session.add(ad)
        await self.session.flush()
        return ad

    async def delete(self, ad: Ad) -> None:
        """Удаляет кампанию в текущей транзакции."""

        await self.session.delete(ad)
