"""Primitivas de seguridad. No se implementa criptografía propia: Argon2id y secrets/hashlib."""

import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_hasher = PasswordHasher()  # Argon2id con parámetros por defecto de argon2-cffi (RFC 9106)

# Hash ficticio para igualar tiempos cuando el usuario no existe (evita enumeración por timing).
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(32))

MIN_PASSWORD_LENGTH = 12


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def new_opaque_token() -> str:
    """Token aleatorio de 256 bits para sesiones, invitaciones y CSRF."""
    return secrets.token_urlsafe(32)


def token_digest(token: str) -> bytes:
    """En base de datos solo se guarda el SHA-256 del token, nunca el token."""
    return hashlib.sha256(token.encode("utf-8")).digest()


def constant_time_equals(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def email_fingerprint(email: str) -> str:
    """Identificador no reversible del correo para auditoría de intentos fallidos."""
    return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()[:32]
