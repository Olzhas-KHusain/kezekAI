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
