import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.categories.models import ExpenseCategory


def list_categories(db: Session, workspace_id: uuid.UUID, include_archived: bool = False):
    stmt = select(ExpenseCategory).where(ExpenseCategory.workspace_id == workspace_id)
    if not include_archived:
        stmt = stmt.where(ExpenseCategory.status == "active")
    return list(db.execute(stmt.order_by(ExpenseCategory.name)).scalars().all())


def get_category(db: Session, workspace_id: uuid.UUID, category_id: uuid.UUID):
    return db.execute(
        select(ExpenseCategory).where(
            ExpenseCategory.id == category_id, ExpenseCategory.workspace_id == workspace_id
        )
    ).scalar_one_or_none()


def name_exists(db: Session, workspace_id: uuid.UUID, parent_id, name: str) -> bool:
    return (
        db.execute(
            select(ExpenseCategory).where(
                ExpenseCategory.workspace_id == workspace_id,
                ExpenseCategory.parent_id == parent_id,
                ExpenseCategory.name == name,
                ExpenseCategory.status == "active",
            )
        ).scalar_one_or_none()
        is not None
    )
