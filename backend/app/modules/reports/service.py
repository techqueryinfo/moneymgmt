import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.modules.expenses.repository import paid_total, paid_totals_by_category
from app.modules.income.queries import received_by_type, received_total
from app.shared.periods import period_bounds


def cash_flow(db: Session, workspace_id: uuid.UUID, period_type: str, anchor: date) -> dict:
    start, end = period_bounds(period_type, anchor)
    income = Decimal(str(received_total(db, workspace_id, start, end)))
    expenses = Decimal(str(paid_total(db, workspace_id, start, end)))
    return {
        "period_start": start,
        "period_end": end,
        "income_received": income,
        "expenses_paid": expenses,
        "net": income - expenses,
        "by_category": [
            {"category_id": str(cid), "total": Decimal(str(amt))}
            for cid, amt in paid_totals_by_category(db, workspace_id, start, end)
        ],
        "income_by_type": [
            {"income_type": t, "total": Decimal(str(amt))}
            for t, amt in received_by_type(db, workspace_id, start, end)
        ],
    }
