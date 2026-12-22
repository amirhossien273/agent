import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings
from app.exceptions.domain import AppError

hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)


def now() -> datetime:
    return datetime.now(UTC)


def matches(encoded: str, password: str) -> bool:
    try:
        return hasher.verify(encoded, password)
    except VerificationError:
        return False


def access_token(user_id: UUID, version: int) -> str:
    config = settings()
    issued_at = now()
    return jwt.encode(
        {
            "sub": str(user_id),
            "ver": version,
            "iat": issued_at,
            "exp": issued_at + timedelta(minutes=config.access_token_expire_minutes),
            "iss": "wordpress-ai-agent",
            "aud": "wordpress-ai-api",
        },
        config.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )


def read_token(token: str) -> tuple[UUID, int]:
    try:
        payload = jwt.decode(
            token,
            settings().jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            issuer="wordpress-ai-agent",
            audience="wordpress-ai-api",
            options={"require": ["sub", "ver", "exp", "iat", "aud", "iss"]},
        )
        return UUID(payload["sub"]), int(payload["ver"])
    except (jwt.PyJWTError, ValueError, TypeError) as error:
        raise AppError(401, "invalid_token", "Sign in to continue.") from error


def refresh_secret() -> str:
    return secrets.token_urlsafe(48)


def token_digest(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def encrypt(value: str) -> str:
    return (
        Fernet(settings().encryption_key.get_secret_value().encode())
        .encrypt(value.encode())
        .decode()
    )


def decrypt(value: str) -> str:
    try:
        return (
            Fernet(settings().encryption_key.get_secret_value().encode())
            .decrypt(value.encode())
            .decode()
        )
    except InvalidToken as error:
        raise AppError(
            503, "credential_unavailable", "Stored credentials cannot be opened."
        ) from error
