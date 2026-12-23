from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Role, User
from app.schemas.user import SignupRequest
from app.security.password import hash_password


def register_customer(db: Session, data: SignupRequest) -> User:
    email = data.email.lower()

    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Email already registered")

    role = db.scalar(select(Role).where(Role.name == "customer"))
    user = User(
        name=data.name,
        email=email,
        password_hash=hash_password(data.password),
        role_id=role.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# ---------- Login / Refresh / Logout ----------
from app.core.time import utcnow
from app.models import RefreshToken
from app.schemas.auth import TokenResponse
from app.security.jwt import create_access_token, create_refresh_token, decode_token
from app.security.password import verify_password
from app.security.ratelimit import clear, is_blocked, record_failure


def _issue_tokens(db: Session, user: User) -> TokenResponse:
    access = create_access_token(user.id)
    refresh, jti, expire_at = create_refresh_token(user.id)
    db.add(RefreshToken(jti=jti, user_id=user.id, expires_at=expire_at))
    db.commit()
    return TokenResponse(access_token=access, refresh_token=refresh)


def login_user(db: Session, email: str, password: str) -> TokenResponse:
    key = email.lower()
    if is_blocked(key):
        raise HTTPException(status_code=429,
                            detail="Too many failed attempts. Try again in 10 minutes")
    user = db.scalar(select(User).where(User.email == key))
    # Same error dono cases mein, taaki pata na chale ki email sahi tha ya password
    if not user or not verify_password(password, user.password_hash):
        record_failure(key)
        raise HTTPException(status_code=401, detail="Invalid email or password")
    clear(key)  # sahi login par counter zero
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")
    return _issue_tokens(db, user)


def refresh_tokens(db: Session, refresh_token: str) -> TokenResponse:
    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    stored = db.scalar(select(RefreshToken).where(RefreshToken.jti == payload["jti"]))
    if not stored or stored.revoked:
        raise HTTPException(status_code=401, detail="Refresh token revoked")
    user = db.get(User, int(payload["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not available")
    stored.revoked = True  # purana token ek baar hi chalega
    return _issue_tokens(db, user)


def logout_user(db: Session, refresh_token: str) -> None:
    payload = decode_token(refresh_token)
    if payload and payload.get("type") == "refresh":
        stored = db.scalar(select(RefreshToken).where(RefreshToken.jti == payload["jti"]))
        if stored:
            stored.revoked = True
            db.commit()
