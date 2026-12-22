import hashlib
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from app.core.config import settings
from app.core.exceptions import AppError

def hash_value(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()

def create_token(subject: str, token_type: str, minutes: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": subject, "type": token_type, "iat": now, "exp": now + timedelta(minutes=minutes)}, settings.jwt_secret, algorithm="HS256")

def decode_token(token: str, expected_type: str) -> dict:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except JWTError as exc:
        raise AppError("Invalid or expired token", 401, "INVALID_TOKEN") from exc
    if payload.get("type") != expected_type:
        raise AppError("Invalid token type", 401, "INVALID_TOKEN_TYPE")
    return payload
