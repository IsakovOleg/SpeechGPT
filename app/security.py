import hmac
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException, status

from app.config import Settings


def authenticate(username: str, password: str, settings: Settings) -> bool:
    user_ok = hmac.compare_digest(username.encode(), settings.api_username.encode())
    pass_ok = hmac.compare_digest(password.encode(), settings.api_password.encode())
    return user_ok and pass_ok


def issue_token(settings: Settings) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": settings.api_username,
            "iat": now,
            "exp": now + timedelta(minutes=settings.token_minutes),
        },
        settings.jwt_secret,
        algorithm="HS256",
    )


def verify_token(token: str, settings: Settings) -> str:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=["HS256"],
            options={"require": ["sub", "exp", "iat"]},
        )
        if payload["sub"] != settings.api_username:
            raise jwt.InvalidTokenError("Unknown subject")
        return str(payload["sub"])
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
