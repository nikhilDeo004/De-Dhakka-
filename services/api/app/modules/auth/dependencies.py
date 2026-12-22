from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.exceptions import AppError
from app.modules.auth.models import User, UserRole
from app.modules.auth.security import decode_token
from uuid import UUID

bearer = HTTPBearer(auto_error=False)

def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if credentials is None:
        raise AppError("Sign in required", 401, "AUTH_REQUIRED")
    payload = decode_token(credentials.credentials, "access")
    try:
        user = db.get(User, UUID(payload["sub"]))
    except (ValueError, KeyError):
        user = None
    if not user or not user.is_active:
        raise AppError("Account unavailable", 401, "ACCOUNT_UNAVAILABLE")
    return user

def require_roles(*roles: UserRole):
    def guard(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise AppError("You do not have permission for this action", 403, "FORBIDDEN")
        return user
    return guard
