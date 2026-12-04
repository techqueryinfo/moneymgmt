from fastapi import Depends

from app.core.exceptions import api_error
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User


def get_current_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_superadmin:
        raise api_error(403, "forbidden", "Admin access required")
    return user
