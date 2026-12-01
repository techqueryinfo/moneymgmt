import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.family.models import FamilyMember


def list_members(db: Session, workspace_id: uuid.UUID, include_archived: bool = False):
    stmt = select(FamilyMember).where(FamilyMember.workspace_id == workspace_id)
    if not include_archived:
        stmt = stmt.where(FamilyMember.status == "active")
    return list(db.execute(stmt.order_by(FamilyMember.created_at)).scalars().all())


def get_member(db: Session, workspace_id: uuid.UUID, member_id: uuid.UUID):
    return db.execute(
        select(FamilyMember).where(
            FamilyMember.id == member_id, FamilyMember.workspace_id == workspace_id
        )
    ).scalar_one_or_none()
