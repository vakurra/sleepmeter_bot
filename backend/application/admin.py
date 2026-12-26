from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

from backend.db.uow import UnitOfWork


UserListSection = Literal["all", "with_records", "new"]


@dataclass(frozen=True)
class AdminUserRow:
    """Строка списка пользователей для административного adapter."""

    first_name: str | None
    username: str | None
    created_at: datetime
    referred_by: str | None
    notifications_enabled: bool
    sleep_records_count: int


@dataclass(frozen=True)
class AdData:
    """Данные рекламной кампании для административного adapter."""

    id: int
    campaign_name: str
    description: str | None


@dataclass(frozen=True)
class AdminUserPage:
    """Страница пользователей для административного adapter."""

    users: tuple[AdminUserRow, ...]
    page: int
    total_pages: int
    total: int


class AdminApplicationService:
    """Координирует административные чтения и изменения данных."""

    def __init__(self, uow_factory: Callable[[], UnitOfWork] = UnitOfWork) -> None:
        self._uow_factory = uow_factory

    async def get_users(self, section: UserListSection) -> list[AdminUserRow]:
        """Возвращает пользователей выбранного административного раздела."""

        async with self._uow_factory() as uow:
            if section == "all":
                rows = await uow.users.get_all_with_stats()
            elif section == "with_records":
                rows = await uow.users.get_all_with_records()
            else:
                rows = [(user, 0) for user in await uow.users.get_new(7)]

            return [
                AdminUserRow(
                    first_name=user.first_name,
                    username=user.username,
                    created_at=user.created_at,
                    referred_by=user.referred_by,
                    notifications_enabled=user.notifications_enabled,
                    sleep_records_count=int(records_count),
                )
                for user, records_count in rows
            ]

    async def get_users_page(
        self,
        *,
        section: UserListSection,
        page: int,
        per_page: int,
    ) -> AdminUserPage:
        """Возвращает страницу пользователей без загрузки полного списка."""

        async with self._uow_factory() as uow:
            rows, total = await uow.users.get_page_with_stats(
                section=section,
                page=page,
                per_page=per_page,
            )

            users = tuple(
                AdminUserRow(
                    first_name=user.first_name,
                    username=user.username,
                    created_at=user.created_at,
                    referred_by=user.referred_by,
                    notifications_enabled=user.notifications_enabled,
                    sleep_records_count=int(records_count),
                )
                for user, records_count in rows
            )
            total_pages = max(1, (total + per_page - 1) // per_page)
            return AdminUserPage(
                users=users,
                page=max(1, min(page, total_pages)),
                total_pages=total_pages,
                total=total,
            )

    async def get_admin_ids(self) -> list[int]:
        """Возвращает Telegram ID пользователей с ролью ADMIN."""

        async with self._uow_factory() as uow:
            return [user.id for user in await uow.users.get_admins()]

    async def get_today_new_records_count(self) -> int:
        """Возвращает количество новых записей за текущий день."""

        async with self._uow_factory() as uow:
            return await uow.sleep_records.count_created_on(date.today())

    async def get_ads(self) -> list[AdData]:
        """Возвращает все рекламные кампании."""

        async with self._uow_factory() as uow:
            return [self._ad_data(ad) for ad in await uow.ads.get_all()]

    async def get_ad(self, ad_id: int) -> AdData | None:
        """Возвращает рекламную кампанию по ID."""

        async with self._uow_factory() as uow:
            ad = await uow.ads.get_by_id(ad_id)
            return self._ad_data(ad) if ad is not None else None

    async def get_ad_referred_users_count(self, campaign_name: str) -> int:
        """Возвращает число пользователей, пришедших по кампании."""

        async with self._uow_factory() as uow:
            return await uow.users.count_referred_by(campaign_name)

    async def has_ad(self, campaign_name: str) -> bool:
        """Проверяет занятость названия рекламной кампании."""

        async with self._uow_factory() as uow:
            return await uow.ads.get_by_campaign_name(campaign_name) is not None

    async def create_ad(self, campaign_name: str, description: str) -> AdData:
        """Создает кампанию и фиксирует транзакцию."""

        async with self._uow_factory() as uow:
            ad = await uow.ads.create(campaign_name, description)
            await uow.commit()
            return self._ad_data(ad)

    async def delete_ad(self, ad_id: int) -> bool:
        """Удаляет кампанию и возвращает факт существования."""

        async with self._uow_factory() as uow:
            ad = await uow.ads.get_by_id(ad_id)
            if ad is None:
                return False
            await uow.ads.delete(ad)
            await uow.commit()
            return True

    @staticmethod
    def _ad_data(ad: object) -> AdData:
        """Преобразует ORM-кампанию в transport-neutral данные."""

        return AdData(
            id=ad.id,
            campaign_name=ad.campaign_name,
            description=ad.description,
        )
