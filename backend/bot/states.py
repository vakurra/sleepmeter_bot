from aiogram.fsm.state import State, StatesGroup


class SleepRecordStates(StatesGroup):
    """Состояния пользовательского мастера записи сна."""

    choose_date = State()
    sleep_start = State()
    sleep_start_manual = State()
    sleep_end = State()
    sleep_end_manual = State()
    sleep_rating = State()


class UserRegistration(StatesGroup):
    """Состояния регистрации пользователя."""

    utc_offset = State()
    reminder_time = State()


class FeedbackStates(StatesGroup):
    """Состояния ввода обратной связи."""

    message = State()


class FeedbackReplyStates(StatesGroup):
    """Состояния ответа администратора на обратную связь."""

    message = State()


class AdStates(StatesGroup):
    """Состояния добавления рекламной кампании."""

    campaign_name = State()
    description = State()
