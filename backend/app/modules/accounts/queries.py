import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.accounts.models import Account


def active_balance_total(db: Session, workspace_id: uuid.UUID) -> Decimal:
    return db.execute(
        select(func.coalesce(func.sum(Account.current_balance), 0)).where(
            Account.workspace_id == workspace_id,
            Account.status == "active",
        )
    ).scalar_one()


def active_count(db: Session, workspace_id: uuid.UUID) -> int:
    return db.execute(
        select(func.count(Account.id)).where(
            Account.workspace_id == workspace_id, Account.status == "active"
        )
    ).scalar_one()
