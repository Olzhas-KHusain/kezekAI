"""Localized Telegram bot replies and booking notifications (ru/kk/en)."""

LANGUAGES = ("ru", "kk", "en")
DEFAULT_LANGUAGE = "ru"
LANGUAGE_NAMES = {"ru": "Русский", "kk": "Қазақша", "en": "English"}

LABELS = {
    "ru": {
        "requested": "Новая заявка",
        "confirmed": "Запись подтверждена",
        "cancelled": "Запись отменена",
        "reassigned": "Изменён исполнитель",
        "completed": "Услуга выполнена",
        "reminder": "Напоминание о записи",
        "early_offer": "Освободилось время раньше",
        "moved": "Запись перенесена",
    },
    "kk": {
        "requested": "Жаңа өтінім",
        "confirmed": "Жазылу расталды",
        "cancelled": "Жазылу жойылды",
        "reassigned": "Орындаушы өзгертілді",
        "completed": "Қызмет орындалды",
        "reminder": "Жазылу туралы еске салу",
        "early_offer": "Ертерек бос уақыт пайда болды",
        "moved": "Жазылу ауыстырылды",
    },
    "en": {
        "requested": "New booking request",
        "confirmed": "Booking confirmed",
        "cancelled": "Booking cancelled",
        "reassigned": "Staff changed",
        "completed": "Service completed",
        "reminder": "Booking reminder",
        "early_offer": "An earlier time is free",
        "moved": "Booking moved",
    },
}

TEXTS = {
    "ru": {
        "start_hint": "Чтобы подключить уведомления, откройте ссылку из личного кабинета KezekAI.",
        "start_done": "Telegram подключён. Уведомления о записях включены. Отключить: /stop. Язык: /language.",
        "start_invalid": "Ссылка недействительна или истекла. Откройте новую ссылку в личном кабинете KezekAI.",
        "chat_busy": "Этот чат Telegram уже подключён к другому аккаунту.",
        "account_inactive": "Аккаунт недоступен.",
        "stop_done": "Уведомления отключены.",
        "chat_message": "Новое сообщение от {name} в KezekAI. Откройте чат в личном кабинете. Отключить уведомления: /stop.",
        "language_current": "Язык сообщений: {name}. Сменить: /language ru, /language kk или /language en.",
        "language_unlinked": "Telegram ещё не подключён. Язык можно выбрать после подключения: /start или в личном кабинете KezekAI.",
        "language_changed": "Язык сообщений изменён: {name}.",
        "language_invalid": "Неизвестный язык. Доступные: ru, kk (kz), en.",
        "notification": (
            "{label}. {name} — {service}. Дата и время по Алматы — {when}. "
            "Управлять записью можно в личном кабинете KezekAI. Для отключения отправьте /stop."
        ),
        "password_reset": (
            "Код для смены пароля KezekAI: {code}. Код действует {minutes} минут. "
            "Если вы не запрашивали смену, просто проигнорируйте сообщение."
        ),
        "early_offer": (
            "Освободилось время раньше: {name} — {service}, {when} (Алматы). "
            "Откройте «Мои записи» на KezekAI, чтобы перенести запись. Для отключения отправьте /stop."
        ),
    },
    "kk": {
        "start_hint": "Хабарламаларды қосу үшін KezekAI жеке кабинетіндегі сілтемені ашыңыз.",
        "start_done": "Telegram қосылды. Жазылулар туралы хабарламалар қосулы. Өшіру: /stop. Тіл: /language.",
        "start_invalid": "Сілтеме жарамсыз немесе мерзімі өткен. KezekAI жеке кабинетінде жаңа сілтеме ашыңыз.",
        "chat_busy": "Бұл Telegram чаты басқа аккаунтқа қосылған.",
        "account_inactive": "Аккаунт қолжетімсіз.",
        "stop_done": "Хабарламалар өшірілді.",
        "chat_message": "KezekAI ішінде {name} пайдаланушысынан жаңа хабарлама. Жеке кабинетте чатты ашыңыз. Хабарламаларды өшіру: /stop.",
        "language_current": "Хабарлама тілі: {name}. Өзгерту: /language ru, /language kk немесе /language en.",
        "language_unlinked": "Telegram әлі қосылған жоқ. Тілді қосылғаннан кейін таңдауға болады: /start немесе KezekAI жеке кабинетінде.",
        "language_changed": "Хабарлама тілі өзгертілді: {name}.",
        "language_invalid": "Белгісіз тіл. Қолжетімді: ru, kk (kz), en.",
        "notification": (
            "{label}. {name} — {service}. Күні мен уақыты Алматы бойынша — {when}. "
            "Жазылуды KezekAI жеке кабинетінде басқаруға болады. Өшіру үшін /stop жіберіңіз."
        ),
        "password_reset": (
            "KezekAI құпиясөзін өзгерту коды: {code}. Код {minutes} минут жарамды. "
            "Өзгертуді сұрамаған болсаңыз, хабарламаны елемеңіз."
        ),
        "early_offer": (
            "Ертерек бос уақыт пайда болды: {name} — {service}, {when} (Алматы). "
            "Жазылуды ауыстыру үшін KezekAI сайтындағы «Менің жазылуларым» бөлімін ашыңыз. "
            "Өшіру үшін /stop жіберіңіз."
        ),
    },
    "en": {
        "start_hint": "To enable notifications, open the link from your KezekAI account.",
        "start_done": "Telegram connected. Booking notifications are on. Turn off: /stop. Language: /language.",
        "start_invalid": "The link is invalid or expired. Open a new link in your KezekAI account.",
        "chat_busy": "This Telegram chat is already connected to another account.",
        "account_inactive": "The account is not available.",
        "stop_done": "Notifications are turned off.",
        "chat_message": "New message from {name} on KezekAI. Open the chat in your account. Turn off notifications: /stop.",
        "language_current": "Message language: {name}. Change: /language ru, /language kk or /language en.",
        "language_unlinked": "Telegram is not connected yet. You can choose the language after connecting: /start or in your KezekAI account.",
        "language_changed": "Message language changed: {name}.",
        "language_invalid": "Unknown language. Available: ru, kk (kz), en.",
        "notification": (
            "{label}. {name} — {service}. Date and time in Almaty — {when}. "
            "You can manage the booking in your KezekAI account. To turn off notifications, send /stop."
        ),
        "password_reset": (
            "KezekAI password reset code: {code}. The code is valid for {minutes} minutes. "
            "If you did not request a reset, ignore this message."
        ),
        "early_offer": (
            "An earlier time is free: {name} — {service}, {when} (Almaty). "
            "Open My bookings on KezekAI to move your booking. To turn off notifications, send /stop."
        ),
    },
}


def normalize_language(value) -> str | None:
    if not isinstance(value, str):
        return None
    code = value.strip().lower()
    if code == "kz":
        code = "kk"
    return code if code in LANGUAGES else None


def language_from_code(code) -> str:
    if not isinstance(code, str):
        return DEFAULT_LANGUAGE
    lowered = code.strip().lower()
    if lowered.startswith(("kk", "kz")):
        return "kk"
    if lowered.startswith("en"):
        return "en"
    return DEFAULT_LANGUAGE


def text(language: str, key: str, **values) -> str:
    language = normalize_language(language) or DEFAULT_LANGUAGE
    template = TEXTS[language].get(key) or TEXTS[DEFAULT_LANGUAGE][key]
    return template.format(**values) if values else template


def notification_body(language: str, kind: str, name: str, service: str, when: str) -> str:
    language = normalize_language(language) or DEFAULT_LANGUAGE
    if kind == "early_offer":
        return text(language, "early_offer", name=name, service=service, when=when)
    label = LABELS[language].get(kind) or LABELS[DEFAULT_LANGUAGE][kind]
    return text(language, "notification", label=label, name=name, service=service, when=when)
