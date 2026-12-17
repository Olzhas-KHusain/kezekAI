import base64
from uuid import uuid4

from fastapi.testclient import TestClient
from test_owner import API

from app.discovery import CITIES
from app.main import app

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def account(name="Алиса"):
    client = TestClient(app)
    email = uuid4().hex + "@example.com"
    response = client.post(
        API + "/auth/register",
        json={"name": name, "email": email, "password": uuid4().hex},
    )
    assert response.status_code == 201, response.text
    return client, email


def photo_payload(content_type="image/png", raw=PNG):
    return dict(content_type=content_type, data=base64.b64encode(raw).decode())


def test_client_profile_edit_public_page_and_visibility(client):
    owner, email = account()
    user_id = owner.get(API + "/auth/me").json()["id"]
    initial = owner.get(API + "/profile/me")
    assert initial.status_code == 200
    assert initial.json()["photo_url"] is None
    assert initial.json()["profile_visible"] is True

    city_id = CITIES[0]["id"]
    payload = dict(
        name="Алиса Ким",
        description="  Люблю чистоту и порядок  ",
        city_id=city_id,
        phone="+7 777 123 45 67",
        instagram="https://instagram.com/alice",
        telegram="https://t.me/alice",
        whatsapp="https://wa.me/77771234567",
        website="https://alice.kz",
        profile_visible=True,
    )
    updated = owner.put(API + "/profile/me", json=payload)
    assert updated.status_code == 200, updated.text
    saved = updated.json()
    assert saved["name"] == "Алиса Ким"
    assert saved["description"] == "Люблю чистоту и порядок"
    assert saved["city_id"] == city_id
    assert saved["phone"] == "+7 777 123 45 67"
    assert owner.get(API + "/auth/me").json()["name"] == "Алиса Ким"

    public = client.get(API + f"/public/clients/{user_id}")
    assert public.status_code == 200
    data = public.json()
    assert data["name"] == "Алиса Ким"
    assert data["description"] == saved["description"]
    assert data["instagram"] == "https://instagram.com/alice"
    assert "email" not in data

    uploaded = owner.post(API + "/profile/me/photo", json=photo_payload())
    assert uploaded.status_code == 200, uploaded.text
    assert uploaded.json()["photo_url"].startswith("/profile/me/photo?v=")
    own_photo = owner.get(API + uploaded.json()["photo_url"])
    assert own_photo.status_code == 200 and own_photo.content == PNG
    public_photo_url = client.get(API + f"/public/clients/{user_id}").json()["photo_url"]
    assert public_photo_url.startswith(f"/public/clients/{user_id}/photo?v=")
    served = client.get(API + public_photo_url)
    assert served.status_code == 200
    assert served.headers["content-type"] == "image/png"
    assert served.content == PNG
    assert owner.post(
        API + "/profile/me/photo", json=photo_payload("image/png", b"not an image")
    ).status_code == 422

    cleared = owner.put(API + "/profile/me", json=dict(payload, description="", website=""))
    assert cleared.status_code == 200
    assert cleared.json()["description"] is None and cleared.json()["website"] is None
    for bad in [dict(payload, city_id=999999), dict(payload, website="javascript:alert(1)")]:
        assert owner.put(API + "/profile/me", json=bad).status_code == 422

    hidden = owner.put(API + "/profile/me", json=dict(payload, profile_visible=False))
    assert hidden.status_code == 200 and hidden.json()["profile_visible"] is False
    assert client.get(API + f"/public/clients/{user_id}").status_code == 404
    assert client.get(API + f"/public/clients/{user_id}/photo").status_code == 404

    removed = owner.delete(API + "/profile/me/photo")
    assert removed.status_code == 200 and removed.json()["photo_url"] is None
    assert owner.get(API + "/profile/me/photo").status_code == 404
