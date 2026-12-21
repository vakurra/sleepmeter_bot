from backend.bot.keyboards.builders import get_reply_keyboard
from backend.shared.constants import emoji


start_reply_kb = get_reply_keyboard(
    buttons={
        "Сделать запись за сегодня": ("success", emoji.MOON),
        "Изменить/добавить запись": (None, emoji.UPDATE),
        "Статистика": ("primary", emoji.STATISTICS),
        "Настройки": ("primary", emoji.SETTINGS),
        "Блог": (None, emoji.CHANNEL),
        "FAQ": (None, emoji.FAQ),
        "Поддержка": (None, emoji.FEEDBACK),
    },
    placeholder="Выбери кнопку",
    sizes=(1, 1, 2, 3),
)
