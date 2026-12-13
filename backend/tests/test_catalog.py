from test_owner import API, owner


def test_templates_and_extras(client):
    admin, data = owner(template="cleaning")
    assert {x["key"] for x in client.get(API + "/public/templates").json()} == {
        "cleaning",
        "car_wash",
        "barbershop",
    }
    services = API + "/admin/services"
    service = admin.get(services).json()[0]
    assert service["price_kzt"] == 12000 and service["addons"][0]["price_kzt"] == 3000
    bad = dict(name="Уборка", price_kzt=-1, duration_minutes=0)
    assert admin.post(services, json=bad).status_code == 422
    other, _ = owner()
    assert (
        other.put(
            services + "/" + service["id"],
            json=dict(name="Уборка", price_kzt=1, duration_minutes=30),
        ).status_code
        == 404
    )



def test_priced_quote_uses_only_current_business_addons():
    from test_slots import create_team, quote, tomorrow

    admin, slug, service, _ = create_team()
    _, _, foreign_service, _ = create_team()
    assert quote(admin, slug, service, extras=False)["total_price_kzt"] == 12000
    path = API + "/public/businesses/" + slug + "/availability"
    params = {"service_id": service["id"], "day": tomorrow()}
    foreign = foreign_service["addons"][0]["id"]
    assert admin.get(path, params={**params, "addon_ids": foreign}).status_code == 404
    assert admin.put(API + "/admin/services/" + service["id"], json={
        "name": service["name"], "price_kzt": 14000, "duration_minutes": 100,
        "addons": [{"name": "Окна", "price_kzt": 4000, "duration_minutes": 20}],
    }).is_success
    edited = admin.get(API + "/admin/services").json()[0]
    result = quote(admin, slug, edited)
    assert (result["total_price_kzt"], result["duration_minutes"]) == (18000, 120)
