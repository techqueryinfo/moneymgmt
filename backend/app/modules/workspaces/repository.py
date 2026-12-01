import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.workspaces.models import Workspace, WorkspaceMember


def list_workspaces_for_user(db: Session, user_id: uuid.UUID) -> list[Workspace]:
    rows = (
        db.execute(
            select(Workspace)
            .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
            .where(WorkspaceMember.user_id == user_id, WorkspaceMember.status == "active")
        )
        .scalars()
        .all()
    )
    return list(rows)
