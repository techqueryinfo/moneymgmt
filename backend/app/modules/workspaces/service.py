from sqlalchemy.orm import Session

from app.modules.users.models import User
from app.modules.workspaces.models import Workspace, WorkspaceMember


def create_workspace(db: Session, user: User, name: str, ws_type: str) -> Workspace:
    ws = Workspace(
        name=name, type=ws_type, owner_id=user.id, currency=user.currency, timezone=user.timezone
    )
    db.add(ws)
    db.flush()
    db.add(
        WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner", member_relation="self")
    )
    db.commit()
    db.refresh(ws)
    return ws
