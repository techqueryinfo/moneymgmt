import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.accounts.repository import get_account
from app.modules.accounts.service import apply_balance_delta
from app.modules.audit.service import record_audit
from app.modules.expenses.models import Expense, ExpenseAllocation


def _validate_allocations(amount: Decimal, allocations: list[dict]):
    if not allocations:
        return
    total = sum((Decimal(str(a["amount"])) for a in allocations), Decimal("0"))
    if total != amount:
        raise api_error(400, "allocation_mismatch",
                        "Allocations must sum to the expense amount",
                        {"expected": str(amount), "got": str(total)})


def _save_allocations(db: Session, expense: Expense, allocations: list[dict]):
    db.query(ExpenseAllocation).filter_by(expense_id=expense.id).delete()
    for a in allocations:
        db.add(ExpenseAllocation(
            workspace_id=expense.workspace_id, expense_id=expense.id,
            member_id=uuid.UUID(a["member_id"]), amount=Decimal(str(a["amount"])),
        ))
    db.flush()


def _post_payment(db: Session, expense: Expense, account, actor_id):
    expense.account_id = account.id
    expense.status = "paid"
    apply_balance_delta(
        db, account, -expense.amount, expense.expense_date, "expense",
        note=expense.merchant or "Expense", ref_type="expense", ref_id=expense.id,
    )
    record_audit(db, expense.workspace_id, actor_id, "expense", expense.id, "posted",
                 {"status": {"old": "planned", "new": "paid"}})


def create_expense(db: Session, workspace_id: uuid.UUID, data: dict, actor_id) -> Expense:
    _validate_allocations(data["amount"], data.get("allocations") or [])
    expense = Expense(
        workspace_id=workspace_id,
        category_id=uuid.UUID(data["category_id"]),
        amount=data["amount"],
        expense_date=data["expense_date"],
        paid_by_member_id=uuid.UUID(data["paid_by_member_id"]) if data.get("paid_by_member_id") else None,
        beneficiary_member_id=uuid.UUID(data["beneficiary_member_id"]) if data.get("beneficiary_member_id") else None,
        merchant=data.get("merchant"),
        description=data.get("description"),
        is_shared=bool(data.get("is_shared")),
        is_recurring=bool(data.get("is_recurring")),
        notes=data.get("notes"),
        status="planned",
    )
    db.add(expense)
    db.flush()
    _save_allocations(db, expense, data.get("allocations") or [])

    if data.get("status") == "paid":
        if not data.get("account_id"):
            raise api_error(400, "payment_requires_account", "A paid expense needs account_id")
        account = get_account(db, workspace_id, uuid.UUID(data["account_id"]))
        if account is None:
            raise api_error(400, "invalid_account", "Account not found in this workspace")
        _post_payment(db, expense, account, actor_id)

    db.commit()
    db.refresh(expense)
    return expense


def pay_expense(db: Session, expense: Expense, account, actor_id):
    if expense.status != "planned":
        raise api_error(409, "not_planned", "Only planned expenses can be paid")
    _post_payment(db, expense, account, actor_id)
    db.commit()
    db.refresh(expense)
    return expense


def cancel_expense(db: Session, expense: Expense, actor_id):
    if expense.status != "planned":
        raise api_error(409, "cannot_cancel", "Only planned expenses can be cancelled")
    expense.status = "cancelled"
    record_audit(db, expense.workspace_id, actor_id, "expense", expense.id, "cancelled",
                 {"status": {"old": "planned", "new": "cancelled"}})
    db.commit()
    db.refresh(expense)
    return expense


def reverse_expense(db: Session, expense: Expense, actor_id):
    if expense.status != "paid":
        raise api_error(409, "cannot_reverse", "Only paid expenses can be reversed")
    account = get_account(db, expense.workspace_id, expense.account_id)
    apply_balance_delta(
        db, account, expense.amount, expense.expense_date, "reversal",
        note=f"Reversal of {expense.merchant or 'expense'}", ref_type="expense", ref_id=expense.id,
    )
    expense.status = "reversed"
    expense.reversed_at = datetime.now(timezone.utc)
    record_audit(db, expense.workspace_id, actor_id, "expense", expense.id, "reversed",
                 {"status": {"old": "paid", "new": "reversed"}})
    db.commit()
    db.refresh(expense)
    return expense
