from backend.bot.keyboards.builders import get_inline_keyboard
from backend.shared.constants import emoji


def get_feedback_kb():
    """Кнопки обратной связи."""

    return get_inline_keyboard(
        buttons={
            "Отмена": ("feedback_cancel", "danger", emoji.CANCEL),
        },
        sizes=(1,),
    )


def get_feedback_answer_kb(user_id: int):
    """Кнопка ответа на feedback."""

    return get_inline_keyboard(
        buttons={"Ответить": (f"feedback_reply:{user_id}", "success", None)},
        sizes=(1,),
    )


def get_feedback_answer_cancel_kb():
    """Кнопка отмены ответа."""

    return get_inline_keyboard(
        buttons={"Отменить": ("feedback_reply_cancel", "danger", emoji.CANCEL)},
        sizes=(1,),
    )
