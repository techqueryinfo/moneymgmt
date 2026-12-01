import uuid

from sqlalchemy.orm import Session

from app.modules.family.models import FamilyMember
from app.modules.users.models import User
from app.modules.workspaces.models import WorkspaceMember


def create_self_member(
    db: Session, workspace_id: uuid.UUID, user: User, workspace_member: WorkspaceMember
) -> FamilyMember:
    member = FamilyMember(
        workspace_id=workspace_id,
        user_id=user.id,
        workspace_member_id=workspace_member.id,
        name=user.full_name,
        relation="self",
    )
    db.add(member)
    db.flush()
    return member
