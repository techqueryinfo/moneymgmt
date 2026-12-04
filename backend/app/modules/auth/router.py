from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.modules.auth.schemas import LoginIn, RegisterIn, UserOut
from app.modules.auth.service import authenticate, register_user

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

_SECURE = settings.environment == "production"


def _set_auth_cookies(response: Response, user_id: str):
    response.set_cookie(
        "access_token",
        create_access_token(user_id),
        httponly=True,
        samesite="lax",
        secure=_SECURE,
        max_age=settings.jwt_access_minutes * 60,
    )
    response.set_cookie(
        "refresh_token",
        create_refresh_token(user_id),
        httponly=True,
        samesite="lax",
        secure=_SECURE,
        max_age=settings.jwt_refresh_days * 86400,
    )


def _user_out(user) -> UserOut:
    return UserOut(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        timezone=user.timezone,
        currency=user.currency,
        is_superadmin=getattr(user, "is_superadmin", False),
    )


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    user = register_user(db, body.email, body.password, body.full_name)
    return _user_out(user)


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = authenticate(db, body.email, body.password)
    _set_auth_cookies(response, str(user.id))
    return _user_out(user)


@router.post("/refresh")
def refresh(request: Request, response: Response):
    token = request.cookies.get("refresh_token")
    if not token:
        raise api_error(401, "not_authenticated", "No refresh token")
    payload = decode_token(token)
    if payload.get("type") != "refresh":
        raise api_error(401, "invalid_token", "Invalid token type")
    response.set_cookie(
        "access_token",
        create_access_token(payload["sub"]),
        httponly=True,
        samesite="lax",
        secure=_SECURE,
        max_age=settings.jwt_access_minutes * 60,
    )
    return {"status": "refreshed"}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return {"status": "logged_out"}
