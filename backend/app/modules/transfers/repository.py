import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.transfers.models import Transfer


def list_transfers(db: Session, workspace_id: uuid.UUID):
    return list(
        db.execute(
            select(Transfer)
            .where(Transfer.workspace_id == workspace_id)
            .order_by(Transfer.transfer_date.desc())
        ).scalars().all()
    )


def get_transfer(db: Session, workspace_id: uuid.UUID, transfer_id: uuid.UUID):
    return db.execute(
        select(Transfer).where(
            Transfer.id == transfer_id, Transfer.workspace_id == workspace_id
        )
    ).scalar_one_or_none()
