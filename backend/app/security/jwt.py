import uuid
from datetime import timedelta

from jose import JWTError, jwt

from app.core.config import settings
from app.core.time import utcnow


def _create_token(user_id: int, token_type: str, expires: timedelta) -> tuple[str, str, object]:
    jti = uuid.uuid4().hex
    expire_at = utcnow() + expires
    payload = {"sub": str(user_id), "type": token_type, "jti": jti, "exp": expire_at}
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)
    return token, jti, expire_at


def create_access_token(user_id: int) -> str:
    token, _, _ = _create_token(user_id, "access", timedelta(minutes=settings.access_token_minutes))
    return token


def create_refresh_token(user_id: int) -> tuple[str, str, object]:
    return _create_token(user_id, "refresh", timedelta(days=settings.refresh_token_days))


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None
