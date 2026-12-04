import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.expenses.models import Expense, ExpenseAllocation
from app.shared.periods import period_bounds


def list_expenses(db: Session, workspace_id: uuid.UUID, status: str | None = None):
    stmt = select(Expense).where(Expense.workspace_id == workspace_id)
    if status:
        stmt = stmt.where(Expense.status == status)
    return list(db.execute(stmt.order_by(Expense.expense_date.desc())).scalars().all())


def get_expense(db: Session, workspace_id: uuid.UUID, expense_id: uuid.UUID):
    return db.execute(
        select(Expense).where(Expense.id == expense_id, Expense.workspace_id == workspace_id)
    ).scalar_one_or_none()


def get_allocations(db: Session, expense_id: uuid.UUID):
    return list(
        db.execute(
            select(ExpenseAllocation).where(ExpenseAllocation.expense_id == expense_id)
        ).scalars().all()
    )


def paid_totals_by_category(db: Session, workspace_id: uuid.UUID, start: date, end: date):
    return db.execute(
        select(Expense.category_id, func.coalesce(func.sum(Expense.amount), 0))
        .where(
            Expense.workspace_id == workspace_id,
            Expense.status == "paid",
            Expense.expense_date >= start,
            Expense.expense_date < end,
        )
        .group_by(Expense.category_id)
    ).all()


def paid_total(db: Session, workspace_id: uuid.UUID, start: date, end: date) -> Decimal:
    return db.execute(
        select(func.coalesce(func.sum(Expense.amount), 0)).where(
            Expense.workspace_id == workspace_id,
            Expense.status == "paid",
            Expense.expense_date >= start,
            Expense.expense_date < end,
        )
    ).scalar_one()


def planned_committed_total(db: Session, workspace_id: uuid.UUID, from_date: date) -> Decimal:
    return db.execute(
        select(func.coalesce(func.sum(Expense.amount), 0)).where(
            Expense.workspace_id == workspace_id,
            Expense.status == "planned",
            Expense.expense_date >= from_date,
        )
    ).scalar_one()


def category_totals(db: Session, workspace_id: uuid.UUID, month: str):
    """month is 'YYYY-MM'. Totals paid expenses in that month by category."""
    start, end = period_bounds("month", date.fromisoformat(f"{month}-01"))
    return paid_totals_by_category(db, workspace_id, start, end)
