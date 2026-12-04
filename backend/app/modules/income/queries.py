import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.income.models import IncomeTransaction


def received_total(db: Session, workspace_id: uuid.UUID, start: date, end: date) -> Decimal:
    return db.execute(
        select(func.coalesce(func.sum(IncomeTransaction.amount), 0)).where(
            IncomeTransaction.workspace_id == workspace_id,
            IncomeTransaction.status == "received",
            IncomeTransaction.received_date >= start,
            IncomeTransaction.received_date < end,
        )
    ).scalar_one()


def received_by_type(db: Session, workspace_id: uuid.UUID, start: date, end: date):
    return db.execute(
        select(IncomeTransaction.income_type, func.coalesce(func.sum(IncomeTransaction.amount), 0))
        .where(
            IncomeTransaction.workspace_id == workspace_id,
            IncomeTransaction.status == "received",
            IncomeTransaction.received_date >= start,
            IncomeTransaction.received_date < end,
        )
        .group_by(IncomeTransaction.income_type)
    ).all()


def upcoming_expected_total(db: Session, workspace_id: uuid.UUID, from_date: date, to_date: date) -> Decimal:
    return db.execute(
        select(func.coalesce(func.sum(IncomeTransaction.amount), 0)).where(
            IncomeTransaction.workspace_id == workspace_id,
            IncomeTransaction.status == "expected",
            IncomeTransaction.expected_date >= from_date,
            IncomeTransaction.expected_date <= to_date,
        )
    ).scalar_one()
