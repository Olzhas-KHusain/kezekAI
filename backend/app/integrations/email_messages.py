"""Localized booking notification emails (ru/kk/en)."""

from app.integrations.telegram_messages import (
    DEFAULT_LANGUAGE,
    LABELS,
    normalize_language,
)

TEXTS = {
    "ru": {
        "notification": (
            "{label}.\n\n"
            "{name} — {service}\n"
            "Дата и время (Алматы): {when}\n\n"
            "Управлять записью можно в личном кабинете KezekAI."
        ),
        "early_offer": (
            "Освободилось время раньше: {name} — {service}, {when} (Алматы).\n\n"
            "Откройте «Мои записи» на KezekAI, чтобы перенести запись."
        ),
    },
    "kk": {
        "notification": (
            "{label}.\n\n"
            "{name} — {service}\n"
            "Күні мен уақыты (Алматы): {when}\n\n"
            "Жазылуды KezekAI жеке кабинетінде басқаруға болады."
        ),
        "early_offer": (
            "Ертерек бос уақыт пайда болды: {name} — {service}, {when} (Алматы).\n\n"
            "Жазылуды ауыстыру үшін KezekAI сайтындағы «Менің жазылуларым» бөлімін ашыңыз."
        ),
    },
    "en": {
        "notification": (
            "{label}.\n\n"
            "{name} — {service}\n"
            "Date and time (Almaty): {when}\n\n"
            "You can manage the booking in your KezekAI account."
        ),
        "early_offer": (
            "An earlier time is free: {name} — {service}, {when} (Almaty).\n\n"
            "Open My bookings on KezekAI to move your booking."
        ),
    },
}


def message(language: str, kind: str, name: str, service: str, when: str):
    language = normalize_language(language) or DEFAULT_LANGUAGE
    label = LABELS[language].get(kind) or LABELS[DEFAULT_LANGUAGE][kind]
    subject = f"{label} — {name}"
    key = "early_offer" if kind == "early_offer" else "notification"
    body = TEXTS[language][key].format(
        label=label, name=name, service=service, when=when
    )
    return subject, body
