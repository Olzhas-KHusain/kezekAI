import base64
import binascii

from fastapi import HTTPException
from fastapi.responses import Response

MAX_PHOTO_BYTES = 2 * 1024 * 1024


def matches_image(content_type: str, raw: bytes) -> bool:
    if content_type == "image/jpeg":
        return raw[:3] == b"\xff\xd8\xff"
    if content_type == "image/png":
        return raw[:8] == b"\x89PNG\r\n\x1a\n"
    if content_type == "image/webp":
        return raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"
    return False


def decode_photo(payload) -> tuple[bytes, str]:
    try:
        raw = base64.b64decode(payload.data, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(422, "Некорректный файл изображения") from None
    if not raw:
        raise HTTPException(422, "Файл изображения пуст")
    if len(raw) > MAX_PHOTO_BYTES:
        raise HTTPException(422, "Файл больше 2 МБ")
    if not matches_image(payload.content_type, raw):
        raise HTTPException(422, "Поддерживаются только JPEG, PNG и WebP")
    return raw, payload.content_type


def photo_url(business, photo, *, admin: bool = False) -> str | None:
    if not photo:
        return None
    path = "/admin/business/photo" if admin else f"/public/businesses/{business.slug}/photo"
    return f"{path}?v={int(photo.updated_at.timestamp() * 1_000_000)}"


def photo_response(photo) -> Response:
    if not photo:
        raise HTTPException(404, "Фото не добавлено")
    return Response(
        content=photo.data,
        media_type=photo.content_type,
        headers={
            "Cache-Control": "public, max-age=86400",
            "X-Content-Type-Options": "nosniff",
        },
    )
