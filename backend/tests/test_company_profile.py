import base64
from uuid import uuid4

from fastapi.testclient import TestClient
from test_owner import API, HOURS, owner
from test_team import create_team

from app.main import app

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32


def photo_payload(content_type="image/png", raw=PNG):
    return dict(content_type=content_type, data=base64.b64encode(raw).decode())


def test_owner_edits_company_profile_and_public_page_shows_it(client):
    admin, slug, _, _ = create_team()
    profile = admin.get(API + "/admin/business").json()
    response = admin.put(
        API + "/admin/business",
        json=dict(
            name=profile["name"],
            mode=profile["mode"],
            address=profile["address"],
            description="  Стрижём с 2015 года\nБез записи не приходите  ",
            phone="+7 777 123 45 67",
            instagram="https://instagram.com/arman",
            telegram="https://t.me/arman",
            whatsapp=None,
            website="https://arman.kz",
        ),
    )
    assert response.status_code == 200, response.text
    saved = response.json()
    assert saved["description"] == "Стрижём с 2015 года\nБез записи не приходите"
    assert saved["instagram"] == "https://instagram.com/arman"
    assert saved["whatsapp"] is None
    assert saved["photo_url"] is None

    public = client.get(API + "/public/businesses/" + slug).json()
    assert public["description"] == saved["description"]
    assert public["phone"] == "+7 777 123 45 67"
    assert public["telegram"] == "https://t.me/arman"
    assert public["website"] == "https://arman.kz"
    assert public["photo_url"] is None
    assert [h["opens_at"][:5] for h in public["hours"]] == ["08:00"] * 7


def test_blank_profile_fields_are_cleared(client):
    admin, _, _, _ = create_team()
    profile = admin.get(API + "/admin/business").json()
    base = dict(name=profile["name"], mode=profile["mode"], address=profile["address"])
    assert admin.put(
        API + "/admin/business",
        json=dict(base, description="Текст", phone="+77001112233", website="https://a.kz"),
    ).is_success
    cleared = admin.put(
        API + "/admin/business",
        json=dict(base, description="   ", phone="", website=""),
    )
    assert cleared.status_code == 200
    assert cleared.json()["description"] is None
    assert cleared.json()["phone"] is None
    assert cleared.json()["website"] is None


def test_invalid_links_and_phone_are_rejected(client):
    admin, _, _, _ = create_team()
    profile = admin.get(API + "/admin/business").json()
    base = dict(name=profile["name"], mode=profile["mode"], address=profile["address"])
    for field, value in [
        ("instagram", "instagram.com/arman"),
        ("telegram", "javascript:alert(1)"),
        ("website", "https://arman kz"),
        ("phone", "abc"),
        ("phone", "+1"),
    ]:
        response = admin.put(API + "/admin/business", json=dict(base, **{field: value}))
        assert response.status_code == 422, (field, response.text)


def test_photo_upload_public_serving_and_removal(client):
    admin, slug, _, _ = create_team()
    uploaded = admin.post(API + "/admin/business/photo", json=photo_payload())
    assert uploaded.status_code == 200, uploaded.text
    photo_url = uploaded.json()["photo_url"]
    assert photo_url.startswith("/admin/business/photo?v=")

    admin_photo = admin.get(API + photo_url)
    assert admin_photo.status_code == 200
    assert admin_photo.headers["content-type"] == "image/png"
    assert admin_photo.content == PNG

    public = client.get(API + "/public/businesses/" + slug).json()
    assert public["photo_url"].startswith("/public/businesses/" + slug + "/photo?v=")
    served = client.get(API + public["photo_url"])
    assert served.status_code == 200
    assert served.headers["content-type"] == "image/png"
    assert served.headers["cache-control"] == "public, max-age=86400"
    assert served.content == PNG

    replaced = admin.post(
        API + "/admin/business/photo", json=photo_payload("image/jpeg", JPEG)
    )
    assert replaced.status_code == 200
    assert client.get(API + "/public/businesses/" + slug + "/photo").content == JPEG

    removed = admin.delete(API + "/admin/business/photo")
    assert removed.status_code == 200
    assert removed.json()["photo_url"] is None
    assert client.get(API + "/public/businesses/" + slug + "/photo").status_code == 404
    assert admin.get(API + "/admin/business/photo").status_code == 404


def test_photo_is_validated_by_size_and_signature(client):
    admin, _, _, _ = create_team()
    wrong_type = admin.post(API + "/admin/business/photo", json=photo_payload("image/png", JPEG))
    assert wrong_type.status_code == 422
    spoofed_webp = admin.post(
        API + "/admin/business/photo", json=photo_payload("image/webp", PNG)
    )
    assert spoofed_webp.status_code == 422
    too_big = admin.post(
        API + "/admin/business/photo",
        json=photo_payload("image/png", PNG + b"\x00" * (2 * 1024 * 1024)),
    )
    assert too_big.status_code == 422
    bad_base64 = admin.post(
        API + "/admin/business/photo", json=dict(content_type="image/png", data="не base64")
    )
    assert bad_base64.status_code == 422
    unsupported = admin.post(
        API + "/admin/business/photo", json=dict(content_type="image/gif", data="AAAA")
    )
    assert unsupported.status_code == 422
    assert admin.get(API + "/admin/business").json()["photo_url"] is None


def test_photo_and_profile_are_tenant_scoped(client):
    admin, slug, _, _ = create_team()
    other, other_slug, _, _ = create_team()
    assert admin.post(API + "/admin/business/photo", json=photo_payload()).is_success
    assert other.get(API + "/admin/business/photo").status_code == 404
    assert other.delete(API + "/admin/business/photo").is_success
    assert client.get(API + "/public/businesses/" + slug + "/photo").status_code == 200
    assert client.get(API + "/public/businesses/" + other_slug + "/photo").status_code == 404

    anonymous = TestClient(app)
    assert anonymous.post(API + "/admin/business/photo", json=photo_payload()).status_code == 401
    assert anonymous.delete(API + "/admin/business/photo").status_code == 401
    assert anonymous.get(API + "/admin/business/photo").status_code == 401
    assert anonymous.put(API + "/admin/business", json={}).status_code == 401


def test_unpublished_business_hides_photo(client):
    admin, data = owner()
    slug = data["slug"]
    assert admin.post(API + "/admin/business/photo", json=photo_payload()).is_success
    assert client.get(API + "/public/businesses/" + slug + "/photo").status_code == 404
    assert admin.get(API + "/admin/business/photo").status_code == 200
