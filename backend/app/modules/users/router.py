from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.security import hash_password, verify_password
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import UserOut
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/users", tags=["users"])


class ProfileUpdateIn(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    timezone: str | None = Field(default=None, max_length=64)
    currency: str | None = Field(default=None, max_length=8)


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


def _out(user: User) -> UserOut:
    return UserOut(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        timezone=user.timezone,
        currency=user.currency,
        is_superadmin=user.is_superadmin,
    )


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return _out(user)


@router.patch("/me", response_model=UserOut)
def update_profile(
    body: ProfileUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.full_name is not None:
        user.full_name = body.full_name
    if body.timezone is not None:
        user.timezone = body.timezone
    if body.currency is not None:
        user.currency = body.currency
    db.commit()
    db.refresh(user)
    return _out(user)


@router.post("/me/change-password", status_code=204)
def change_password(
    body: ChangePasswordIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(body.current_password, user.password_hash):
        raise api_error(400, "wrong_password", "Current password is incorrect")
    if body.new_password == body.current_password:
        raise api_error(400, "same_password", "New password must differ from current password")
    user.password_hash = hash_password(body.new_password)
    db.commit()
