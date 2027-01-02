from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from fastapi import Response
from pwdlib import PasswordHash

from app.core.config import settings

COOKIE_NAME = "plainpulse_session"
_JWT_ALG = "HS256"
_SESSION_DAYS = 7
_LIVE_TOKEN_SECONDS = 60

_password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return _password_hasher.verify(password, password_hash)


def create_access_token(user_id: UUID) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "typ": "session",
        "iat": now,
        "exp": now + timedelta(days=_SESSION_DAYS),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=_JWT_ALG)


def decode_access_token(token: str) -> UUID | None:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[_JWT_ALG])
        if payload.get("typ") != "session":
            return None
        return UUID(str(payload["sub"]))
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None


def create_live_token(site_id: UUID) -> str:
    now = datetime.now(UTC)
    payload = {
        "site_id": str(site_id),
        "typ": "live_sse",
        "iat": now,
        "exp": now + timedelta(seconds=_LIVE_TOKEN_SECONDS),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=_JWT_ALG)


def verify_live_token(token: str, site_id: UUID) -> bool:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[_JWT_ALG])
        return payload.get("typ") == "live_sse" and payload.get("site_id") == str(site_id)
    except jwt.InvalidTokenError:
        return False


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.app_env != "local",
        samesite="lax",
        max_age=60 * 60 * 24 * _SESSION_DAYS,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(key=COOKIE_NAME, path="/")
