from backend.bot.keyboards.builders import get_inline_keyboard
from backend.shared.constants import emoji


def get_channel_kb():
    """Кнопка перехода в канал."""

    return get_inline_keyboard(
        buttons={
            "Перейти в канал": (
                "https://t.me/sleepmeter",
                "primary",
                emoji.ARROW,
            ),
        },
        sizes=(1,),
    )