from backend.bot.keyboards.builders import get_inline_keyboard
from backend.shared.constants import emoji


def get_settings_kb(notifications_enabled: bool):
    """Клавиатура настроек."""

    buttons = {
        "Изменить часовой пояс": ("settings_utc_offset", None, emoji.EARTH),
        "Изменить время напоминаний": ("settings_reminder_time", None, emoji.CLOCK),
    }
    buttons["Отключить напоминания" if notifications_enabled else "Включить напоминания"] = (
        "settings_notifications",
        "danger" if notifications_enabled else "success",
        emoji.BELL_OFF if notifications_enabled else emoji.BELL_ON,
    )
    buttons["Донат"] = ("support_dev", "primary", emoji.TGSTAR)
    return get_inline_keyboard(buttons=buttons, sizes=(1, 1, 1, 1))


def get_support_options():
    """Кнопки вариантов доната."""

    return get_inline_keyboard(
        buttons={
            "1": ("support_amount:1", None, emoji.ONE_TGSTAR),
            "10": ("support_amount:10", None, emoji.TWO_TGSTAR),
            "50": ("support_amount:50", None, emoji.THREE_TGSTAR),
            "100": ("support_amount:100", None, emoji.MEGA_TGSTAR),
            "Назад": ("support_back", "danger", emoji.BACK),
        },
        sizes=(4, 1),
    )


def get_settings_utc_offset_kb():
    """Клавиатура изменения integer UTC offset."""

    buttons = {"Назад": ("settings_back", "danger", emoji.BACK), "Москва": ("settings_msk_0", None, emoji.MOSCOW)}
    for offset in range(-9, 10):
        if offset == 0:
            continue
        label = f"Мск +{offset}" if offset > 0 else f"Мск {offset}"
        buttons[label] = (f"settings_msk_{offset}", None, None)
    return get_inline_keyboard(buttons=buttons, sizes=(1, 1, 3))


def get_settings_reminder_time_kb():
    """Клавиатура изменения времени напоминания."""

    buttons = {"Назад": ("settings_back", "danger", emoji.BACK)}
    hour, minute = 4, 30
    while (hour, minute) <= (16, 0):
        value = f"{hour:02}:{minute:02}"
        buttons[value] = (f"settings_time_{value}", None, None)
        minute += 30
        if minute == 60:
            minute = 0
            hour += 1
    return get_inline_keyboard(buttons=buttons, sizes=(1, 4))
