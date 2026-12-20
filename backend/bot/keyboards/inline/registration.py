from backend.bot.keyboards.builders import get_inline_keyboard
from backend.shared.constants import emoji


def get_utc_offset_kb(callback_prefix: str):
    """Клавиатура выбора integer UTC offset."""

    buttons = {"Москва": (f"{callback_prefix}_msk_0", None, emoji.MOSCOW)}
    for offset in range(-9, 10):
        if offset == 0:
            continue
        label = f"Мск +{offset}" if offset > 0 else f"Мск {offset}"
        buttons[label] = (f"{callback_prefix}_msk_{offset}", None, None)
    return get_inline_keyboard(buttons=buttons, sizes=(1, 3))


def get_reminder_time_kb(callback_prefix: str):
    """Клавиатура выбора времени напоминания."""

    buttons = {"Назад": ("reg_back", "danger", emoji.BACK)}
    hour, minute = 4, 30
    while (hour, minute) <= (16, 0):
        value = f"{hour:02}:{minute:02}"
        buttons[value] = (f"{callback_prefix}_time_{value}", None, None)
        minute += 30
        if minute == 60:
            minute = 0
            hour += 1
    return get_inline_keyboard(buttons=buttons, sizes=(1, 4))
