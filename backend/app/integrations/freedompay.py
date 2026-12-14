"""Freedom Pay Merchant API adapter.

Only the payment-page flow is implemented: ``init_payment`` and the signed
``result`` notification. Card data never reaches this server.

Docs:
- https://docs.freedompay.kz/overview-741636m0
- https://docs.freedompay.kz/create-payment-11620859e0
- https://docs.freedompay.kz/result-notify-12007677e0
"""

from dataclasses import dataclass
from hashlib import md5
from hmac import compare_digest
from secrets import token_hex
from typing import Mapping
from xml.etree import ElementTree

import httpx

from app.config import settings

INIT_SCRIPT = "init_payment"
RESULT_SCRIPT = "result"


class FreedomPayError(RuntimeError):
    """The provider rejected a request or returned an unverifiable answer."""


@dataclass(frozen=True)
class InitResult:
    provider_payment_id: str
    redirect_url: str


def make_signature(script: str, params: Mapping[str, object], secret: str) -> str:
    """Signature from the official docs: script;values sorted by name;secret."""
    values = [str(value) for name, value in sorted(params.items()) if name != "pg_sig"]
    material = ";".join([script, *values, secret])
    return md5(material.encode("utf-8")).hexdigest()


def verify_signature(
    script: str, params: Mapping[str, object], secret: str, signature: str | None
) -> bool:
    if not signature:
        return False
    return compare_digest(make_signature(script, params, secret), signature)


def parse_response(text: str) -> dict[str, str]:
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError as exc:
        raise FreedomPayError("Провайдер вернул некорректный ответ") from exc
    return {child.tag: (child.text or "") for child in root}


def init_payment(*, merchant_id: str, secret: str, params: Mapping[str, object]) -> InitResult:
    body = {key: str(value) for key, value in params.items()}
    body.update(pg_merchant_id=merchant_id, pg_salt=token_hex(8))
    body["pg_sig"] = make_signature(INIT_SCRIPT, body, secret)
    try:
        response = httpx.post(
            settings.freedompay_base_url.rstrip("/") + "/" + INIT_SCRIPT,
            data=body,
            timeout=settings.freedompay_timeout_seconds,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise FreedomPayError("Платёжный провайдер недоступен") from exc

    data = parse_response(response.text)
    if data.get("pg_status") != "ok":
        raise FreedomPayError(data.get("pg_error_description") or "Платёж отклонён провайдером")
    if not verify_signature(INIT_SCRIPT, data, secret, data.get("pg_sig")):
        raise FreedomPayError("Ответ провайдера не подписан")
    provider_payment_id = data.get("pg_payment_id", "").strip()
    redirect_url = data.get("pg_redirect_url", "").strip()
    if not provider_payment_id or not redirect_url.startswith("https://"):
        raise FreedomPayError("Провайдер вернул неполный ответ")
    return InitResult(provider_payment_id, redirect_url)
