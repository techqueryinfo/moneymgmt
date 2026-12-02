import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.modules.accounts.models import Account, AccountBalanceSnapshot


def create_account(db: Session, workspace_id: uuid.UUID, data: dict) -> Account:
    opening = data.get("opening_balance") or Decimal("0.00")
    owner = data.get("owner_member_id")
    acc = Account(
        workspace_id=workspace_id,
        name=data["name"],
        account_type=data["account_type"],
        institution=data.get("institution"),
        owner_member_id=uuid.UUID(owner) if owner else None,
        currency=data.get("currency") or "INR",
        opening_balance=opening,
        current_balance=opening,
        masked_identifier=data.get("masked_identifier"),
        is_shared=bool(data.get("is_shared")),
        notes=data.get("notes"),
    )
    db.add(acc)
    db.flush()
    db.add(
        AccountBalanceSnapshot(
            workspace_id=workspace_id,
            account_id=acc.id,
            balance=opening,
            effective_date=date.today(),
            source="manual",
            note="Opening balance",
        )
    )
    db.commit()
    db.refresh(acc)
    return acc


def record_balance(
    db: Session, account: Account, balance: Decimal, effective_date: date, note: str | None
) -> AccountBalanceSnapshot:
    snap = AccountBalanceSnapshot(
        workspace_id=account.workspace_id,
        account_id=account.id,
        balance=balance,
        effective_date=effective_date,
        source="manual",
        note=note,
    )
    db.add(snap)
    account.current_balance = balance
    db.commit()
    db.refresh(snap)
    return snap


def apply_balance_delta(
    db: Session,
    account: Account,
    delta: Decimal,
    effective_date: date,
    source: str,
    note: str | None = None,
    ref_type: str | None = None,
    ref_id=None,
) -> AccountBalanceSnapshot:
    """Adjust an account's balance by delta and record a snapshot. Flush-only;
    the caller commits so multi-row money operations stay atomic."""
    account.current_balance = account.current_balance + delta
    snap = AccountBalanceSnapshot(
        workspace_id=account.workspace_id,
        account_id=account.id,
        balance=account.current_balance,
        effective_date=effective_date,
        source=source,
        note=note,
        ref_type=ref_type,
        ref_id=ref_id,
    )
    db.add(snap)
    db.flush()
    return snap
