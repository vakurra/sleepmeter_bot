from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class AdminUsersPage:
    """Типизированный callback пагинации пользователей."""

    section: Literal["all", "with_records", "new"]
    page: int


def decode_admin_users_page(data: str) -> AdminUsersPage | None:
    """Разбирает callback пагинации или возвращает None для stale payload."""

    parts = data.split(":")
    if len(parts) != 3 or parts[0] != "admin_users_page":
        return None
    if parts[1] == "noop":
        return AdminUsersPage("all", 1)
    if parts[1] not in {"all", "with_records", "new"}:
        return None
    try:
        page = int(parts[2])
    except ValueError:
        return None
    return AdminUsersPage(parts[1], page) if page >= 1 else None


def decode_numeric_callback(data: str, prefix: str) -> int | None:
    """Разбирает callback с целочисленным ID после заданного prefix."""

    if not data.startswith(prefix):
        return None
    raw_id = data.removeprefix(prefix)
    if not raw_id.isdigit():
        return None
    return int(raw_id)


def decode_feedback_reply(data: str) -> int | None:
    """Разбирает callback ответа на обратную связь."""

    return decode_numeric_callback(data, "feedback_reply:")


def decode_support_amount(data: str) -> int | None:
    """Разбирает callback суммы поддержки."""

    amount = decode_numeric_callback(data, "support_amount:")
    return amount if amount in {1, 10, 50, 100} else None
