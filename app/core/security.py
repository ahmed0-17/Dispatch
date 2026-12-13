from datetime import datetime, timedelta, timezone
from uuid import uuid4
import jwt
from pwdlib import PasswordHash
from app.core.config import settings

password_hash = PasswordHash.recommended()
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def create_token(*, subject: str, token_type: str, expires_delta: timedelta,
                 jti: str | None = None) -> tuple[str, str]:
    token_id = jti or uuid4().hex
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject, "type": token_type, "jti": token_id,
        "iat": now, "exp": now + expires_delta,
    }
    token = jwt.encode(payload, settings.SECRET_KEY.get_secret_value(), algorithm=ALGORITHM)
    return token, token_id


def decode_token(token: str) -> dict:
    return jwt.decode(token, settings.SECRET_KEY.get_secret_value(), algorithms=[ALGORITHM])


def issue_token_pair(user_id: str) -> tuple[str, str, str]:
    access, _ = create_token(
        subject=user_id, token_type="access",
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    refresh, jti = create_token(
        subject=user_id, token_type="refresh",
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    return access, refresh, jti
