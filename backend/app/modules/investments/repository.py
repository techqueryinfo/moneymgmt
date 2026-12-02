import uuid

from sqlalchemy.orm import Session

from app.modules.investments.models import Investment


def get_investment(db: Session, inv_id: uuid.UUID, workspace_id: uuid.UUID) -> Investment | None:
    return db.query(Investment).filter_by(id=inv_id, workspace_id=workspace_id).first()


def list_investments(
    db: Session,
    workspace_id: uuid.UUID,
    investment_type: str | None = None,
    status: str | None = None,
    member_id: uuid.UUID | None = None,
) -> list[Investment]:
    q = db.query(Investment).filter_by(workspace_id=workspace_id)
    if investment_type:
        q = q.filter(Investment.investment_type == investment_type)
    if status:
        q = q.filter(Investment.status == status)
    if member_id:
        q = q.filter(Investment.member_id == member_id)
    return q.order_by(Investment.created_at.desc()).all()
