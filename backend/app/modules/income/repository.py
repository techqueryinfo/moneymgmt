import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.income.models import IncomeSource, IncomeTransaction


def list_sources(db: Session, workspace_id: uuid.UUID):
    return list(
        db.execute(
            select(IncomeSource)
            .where(IncomeSource.workspace_id == workspace_id, IncomeSource.status == "active")
            .order_by(IncomeSource.name)
        ).scalars().all()
    )


def get_source(db: Session, workspace_id: uuid.UUID, source_id: uuid.UUID):
    return db.execute(
        select(IncomeSource).where(
            IncomeSource.id == source_id, IncomeSource.workspace_id == workspace_id
        )
    ).scalar_one_or_none()


def list_income(db: Session, workspace_id: uuid.UUID, status: str | None = None):
    stmt = select(IncomeTransaction).where(IncomeTransaction.workspace_id == workspace_id)
    if status:
        stmt = stmt.where(IncomeTransaction.status == status)
    return list(db.execute(stmt.order_by(IncomeTransaction.created_at.desc())).scalars().all())


def get_income(db: Session, workspace_id: uuid.UUID, income_id: uuid.UUID):
    return db.execute(
        select(IncomeTransaction).where(
            IncomeTransaction.id == income_id, IncomeTransaction.workspace_id == workspace_id
        )
    ).scalar_one_or_none()
