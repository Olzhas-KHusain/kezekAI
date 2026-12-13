def template(key, name, mode, service, price, duration, buffer, extra, cost, minutes):
    return dict(
        key=key,
        name=name,
        mode=mode,
        services=[
            dict(
                name=service,
                price_kzt=price,
                duration_minutes=duration,
                buffer_minutes=buffer,
                addons=[dict(name=extra, price_kzt=cost, duration_minutes=minutes)],
            )
        ],
    )


TEMPLATES = [
    template(
        "cleaning",
        "Клининг",
        "at_customer",
        "Уборка квартиры",
        12000,
        90,
        15,
        "Мытьё окон",
        3000,
        30,
    ),
    template(
        "car_wash",
        "Автомойка",
        "at_business",
        "Мойка кузова",
        4000,
        30,
        5,
        "Уборка салона",
        2000,
        20,
    ),
    template(
        "barbershop",
        "Барбершоп",
        "at_business",
        "Стрижка",
        5000,
        45,
        0,
        "Оформление бороды",
        2500,
        15,
    ),
]


def registration_templates():
    from app.config import settings

    if settings.app_env == "production":
        return [{**template, "services": []} for template in TEMPLATES]
    return TEMPLATES
