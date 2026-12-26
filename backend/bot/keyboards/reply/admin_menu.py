from backend.bot.keyboards.builders import get_reply_keyboard
from backend.shared.constants import emoji


admin_reply_kb = get_reply_keyboard(
    buttons={
        "Аналитика": (None, emoji.STATISTICS),
        "Пользователи": (None, emoji.USERS),
        "Реклама": (None, emoji.PROMO),
        "В главное меню": ("danger", emoji.BACK),
        },
    sizes=(1, 2, 1),
)
