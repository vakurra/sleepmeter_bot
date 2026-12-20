from backend.bot.keyboards.builders import get_inline_keyboard
from backend.shared.constants import emoji


def get_settings_kb(notifications_enabled: bool):
    """Клавиатура настроек."""

    buttons = {
        "Изменить часовой пояс": ("settings_utc_offset", "success", emoji.EARTH),
        "Изменить время напоминания": ("settings_reminder_time", "success", emoji.CLOCK),
    }
    buttons["Отключить уведомления" if notifications_enabled else "Включить уведомления"] = (
        "settings_notifications",
        "danger" if notifications_enabled else "success",
        emoji.BELL_OFF if notifications_enabled else emoji.BELL_ON,
    )
    return get_inline_keyboard(buttons=buttons, sizes=(1, 1, 1))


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
