import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.accounts.models import Account, AccountBalanceSnapshot


def list_accounts(db: Session, workspace_id: uuid.UUID, status: str | None = None):
    stmt = select(Account).where(Account.workspace_id == workspace_id)
    if status:
        stmt = stmt.where(Account.status == status)
    return list(db.execute(stmt.order_by(Account.created_at)).scalars().all())


def get_account(db: Session, workspace_id: uuid.UUID, account_id: uuid.UUID):
    return db.execute(
        select(Account).where(
            Account.id == account_id, Account.workspace_id == workspace_id
        )
    ).scalar_one_or_none()


def list_snapshots(db: Session, account_id: uuid.UUID):
    return list(
        db.execute(
            select(AccountBalanceSnapshot)
            .where(AccountBalanceSnapshot.account_id == account_id)
            # Order by recording time (created_at) first: the most recently
            # recorded snapshot is the one current_balance reflects, regardless
            # of its effective_date. effective_date is a secondary tiebreak.
            .order_by(
                AccountBalanceSnapshot.created_at.desc(),
                AccountBalanceSnapshot.effective_date.desc(),
            )
        )
        .scalars()
        .all()
    )
