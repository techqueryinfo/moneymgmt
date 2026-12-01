from sqlalchemy.orm import Session

from app.modules.categories.service import seed_default_categories
from app.modules.family.service import create_self_member
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace, WorkspaceMember


def create_workspace(db: Session, user: User, name: str, ws_type: str) -> Workspace:
    ws = Workspace(
        name=name, type=ws_type, owner_id=user.id, currency=user.currency, timezone=user.timezone
    )
    db.add(ws)
    db.flush()
    member = WorkspaceMember(
        workspace_id=ws.id, user_id=user.id, role="owner", member_relation="self"
    )
    db.add(member)
    db.flush()
    seed_default_categories(db, ws.id)
    create_self_member(db, ws.id, user, member)
    db.commit()
    db.refresh(ws)
    return ws
