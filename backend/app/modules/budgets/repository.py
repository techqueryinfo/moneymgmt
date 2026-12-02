import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.budgets.models import Budget, BudgetCategory


def list_budgets(db: Session, workspace_id: uuid.UUID, status: str | None = None):
    stmt = select(Budget).where(Budget.workspace_id == workspace_id)
    if status:
        stmt = stmt.where(Budget.status == status)
    return list(db.execute(stmt.order_by(Budget.period_start.desc())).scalars().all())


def get_budget(db: Session, workspace_id: uuid.UUID, budget_id: uuid.UUID):
    return db.execute(
        select(Budget).where(Budget.id == budget_id, Budget.workspace_id == workspace_id)
    ).scalar_one_or_none()


def get_lines(db: Session, budget_id: uuid.UUID):
    return list(
        db.execute(
            select(BudgetCategory).where(BudgetCategory.budget_id == budget_id)
        ).scalars().all()
    )
