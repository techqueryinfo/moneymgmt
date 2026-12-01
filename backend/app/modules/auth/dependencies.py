import uuid

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.security import decode_token
from app.modules.users.models import User


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get("access_token")
    if not token:
        raise api_error(401, "not_authenticated", "Authentication required")
    payload = decode_token(token)
    if payload.get("type") != "access":
        raise api_error(401, "invalid_token", "Invalid token type")
    user = db.get(User, uuid.UUID(payload["sub"]))
    if user is None or not user.is_active:
        raise api_error(401, "user_not_found", "User not found or inactive")
    return user
