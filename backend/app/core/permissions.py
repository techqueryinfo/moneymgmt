import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.users.models import User
from app.modules.workspaces.models import WorkspaceMember

_ROLE_ORDER = {"viewer": 0, "member": 1, "admin": 2, "owner": 3}


def require_workspace_access(
    workspace_id: uuid.UUID, user: User, db: Session, *, min_role: str = "viewer"
) -> WorkspaceMember:
    member = db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id,
            WorkspaceMember.status == "active",
        )
    ).scalar_one_or_none()
    if member is None:
        raise api_error(403, "forbidden", "You do not have access to this workspace")
    if _ROLE_ORDER[member.role] < _ROLE_ORDER[min_role]:
        raise api_error(403, "insufficient_role", "Insufficient permissions")
    return member
