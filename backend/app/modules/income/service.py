import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.accounts.repository import get_account
from app.modules.accounts.service import apply_balance_delta
from app.modules.audit.service import record_audit
from app.modules.income.models import IncomeTransaction


def _post_receipt(db: Session, income: IncomeTransaction, account, received_date: date, actor_id):
    income.account_id = account.id
    income.received_date = received_date
    income.status = "received"
    apply_balance_delta(
        db, account, income.amount, received_date, "income",
        note=income.name, ref_type="income", ref_id=income.id,
    )
    record_audit(
        db, income.workspace_id, actor_id, "income", income.id, "posted",
        {"status": {"old": "expected", "new": "received"}},
    )


def create_income(db: Session, workspace_id: uuid.UUID, data: dict, actor_id) -> IncomeTransaction:
    income = IncomeTransaction(
        workspace_id=workspace_id,
        name=data["name"],
        income_type=data["income_type"],
        amount=data["amount"],
        currency=data.get("currency") or "INR",
        received_by_member_id=uuid.UUID(data["received_by_member_id"]) if data.get("received_by_member_id") else None,
        source_id=uuid.UUID(data["source_id"]) if data.get("source_id") else None,
        expected_date=data.get("expected_date"),
        notes=data.get("notes"),
        status="expected",
    )
    db.add(income)
    db.flush()

    if data.get("status") == "received":
        if not data.get("account_id") or not data.get("received_date"):
            raise api_error(400, "receipt_requires_account", "A received income needs account_id and received_date")
        account = get_account(db, workspace_id, uuid.UUID(data["account_id"]))
        if account is None:
            raise api_error(400, "invalid_account", "Account not found in this workspace")
        _post_receipt(db, income, account, data["received_date"], actor_id)

    db.commit()
    db.refresh(income)
    return income


def receive_income(db: Session, income: IncomeTransaction, account, received_date: date, actor_id):
    if income.status != "expected":
        raise api_error(409, "not_expected", "Only expected income can be received")
    _post_receipt(db, income, account, received_date, actor_id)
    db.commit()
    db.refresh(income)
    return income


def cancel_income(db: Session, income: IncomeTransaction, actor_id):
    if income.status != "expected":
        raise api_error(409, "cannot_cancel", "Only expected income can be cancelled")
    income.status = "cancelled"
    record_audit(db, income.workspace_id, actor_id, "income", income.id, "cancelled",
                 {"status": {"old": "expected", "new": "cancelled"}})
    db.commit()
    db.refresh(income)
    return income


def reverse_income(db: Session, income: IncomeTransaction, actor_id):
    from datetime import datetime, timezone

    if income.status != "received":
        raise api_error(409, "cannot_reverse", "Only received income can be reversed")
    account = get_account(db, income.workspace_id, income.account_id)
    apply_balance_delta(
        db, account, -income.amount, income.received_date or date.today(), "reversal",
        note=f"Reversal of {income.name}", ref_type="income", ref_id=income.id,
    )
    income.status = "reversed"
    income.reversed_at = datetime.now(timezone.utc)
    record_audit(db, income.workspace_id, actor_id, "income", income.id, "reversed",
                 {"status": {"old": "received", "new": "reversed"}})
    db.commit()
    db.refresh(income)
    return income
