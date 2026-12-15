"""Encryption for per-business payment credentials.

Merchant secrets must never be returned by the API or written to logs. They are
stored as Fernet tokens and decrypted only when a payment is created or a
callback is verified.
"""

from cryptography.fernet import Fernet, InvalidToken

from app.config import settings

_FERNET = Fernet(settings.payments_encryption_key.encode()) if settings.payments_ready else None


class PaymentSecretError(RuntimeError):
    pass


def encrypt_secret(value: str) -> str:
    if _FERNET is None:
        raise PaymentSecretError("PAYMENTS_ENCRYPTION_KEY is not configured")
    return _FERNET.encrypt(value.encode()).decode()


def decrypt_secret(token: str) -> str:
    if _FERNET is None:
        raise PaymentSecretError("PAYMENTS_ENCRYPTION_KEY is not configured")
    try:
        return _FERNET.decrypt(token.encode()).decode()
    except InvalidToken:
        raise PaymentSecretError("Payment secret cannot be decrypted") from None
