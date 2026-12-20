from backend.bot.keyboards.builders import get_reply_keyboard
from backend.shared.constants import emoji


admin_reply_kb = get_reply_keyboard(
    buttons={"Пользователи": (None, emoji.USERS), "Реклама": (None, emoji.PROMO)},
    sizes=(1,),
)
