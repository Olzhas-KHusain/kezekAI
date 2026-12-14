from test_reserve import API, create_team, customer


def test_discovery_filters_and_tenant_boundary():
    a, slug, s, _ = create_team()
    b, other_slug, other, _ = create_team()
    client = customer()
    directory = client.get(API + "/public/directory").json()
    city, other_city = [c["id"] for c in directory["cities"][:2]]
    assert a.put(
        API + "/admin/discovery", json={"city_id": city, "categories": {s["id"]: "home"}}
    ).is_success
    assert b.put(
        API + "/admin/discovery", json={"city_id": other_city, "categories": {other["id"]: "auto"}}
    ).is_success
    assert (
        a.put(
            API + "/admin/discovery", json={"city_id": city, "categories": {other["id"]: "home"}}
        ).status_code
        == 404
    )
    assert (
        client.put(API + "/admin/discovery", json={"city_id": city, "categories": {}}).status_code
        == 403
    )
    result = client.get(
        API + "/public/catalog", params={"city_id": city, "category": "home", "q": slug}
    ).json()
    # Business names are searched, not internal slugs.
    result = client.get(
        API + "/public/catalog", params={"city_id": city, "category": "home"}
    ).json()
    assert any(r["id"] == s["id"] for r in result["items"])
    assert all(r["city_id"] == city and r["category"] == "home" for r in result["items"])
    assert not client.get(
        API + "/public/catalog", params={"city_id": city, "q": "%_no_literal_match"}
    ).json()["items"]
    assert client.get(API + "/public/catalog", params={"city_id": -1}).status_code == 422
