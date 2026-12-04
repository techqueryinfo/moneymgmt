import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.modules.accounts.queries import active_balance_total, active_count
from app.modules.budgets.models import Budget
from app.modules.budgets.service import compute_budget
from app.modules.expenses.repository import (
    list_expenses,
    paid_total,
    paid_totals_by_category,
    planned_committed_total,
)
from app.modules.income.queries import received_total, upcoming_expected_total
from app.modules.income.repository import list_income
from app.modules.transfers.repository import list_transfers
from app.shared.periods import period_bounds


_CENTS = Decimal("0.01")


def safe_to_spend(db: Session, workspace_id: uuid.UUID, reserve: Decimal) -> dict:
    today = date.today()
    month_end = period_bounds("month", today)[1]
    cash = Decimal(str(active_balance_total(db, workspace_id)))
    upcoming = Decimal(str(upcoming_expected_total(db, workspace_id, today, month_end)))
    committed = Decimal(str(planned_committed_total(db, workspace_id, today)))
    reserve = Decimal(str(reserve or 0))
    sts = cash + upcoming - committed - reserve
    return {
        "available_cash": cash.quantize(_CENTS),
        "upcoming_income": upcoming.quantize(_CENTS),
        "committed_out": committed.quantize(_CENTS),
        "reserve": reserve.quantize(_CENTS),
        "safe_to_spend": sts.quantize(_CENTS),
        "excludes_planned_savings": True,
        "insufficient_data": active_count(db, workspace_id) == 0,
    }


def _recent(db: Session, workspace_id: uuid.UUID, limit: int = 10) -> list[dict]:
    items = []
    for i in list_income(db, workspace_id)[:limit]:
        items.append({"kind": "income", "id": str(i.id), "label": i.name,
                      "amount": i.amount, "date": i.created_at, "status": i.status})
    for e in list_expenses(db, workspace_id)[:limit]:
        items.append({"kind": "expense", "id": str(e.id), "label": e.merchant or "Expense",
                      "amount": e.amount, "date": e.created_at, "status": e.status})
    for t in list_transfers(db, workspace_id)[:limit]:
        items.append({"kind": "transfer", "id": str(t.id), "label": "Transfer",
                      "amount": t.amount, "date": t.created_at, "status": t.status})
    items.sort(key=lambda x: x["date"], reverse=True)
    return [
        {"kind": it["kind"], "id": it["id"], "label": it["label"],
         "amount": it["amount"], "date": it["date"].date().isoformat(), "status": it["status"]}
        for it in items[:limit]
    ]


def summary(db: Session, workspace_id: uuid.UUID, month: str, reserve: Decimal) -> dict:
    start, end = period_bounds("month", date.fromisoformat(f"{month}-01"))
    income = Decimal(str(received_total(db, workspace_id, start, end)))
    expenses = Decimal(str(paid_total(db, workspace_id, start, end)))

    budget = db.query(Budget).filter_by(
        workspace_id=workspace_id, period_type="month", period_start=start, status="active"
    ).first()
    budget_pct = compute_budget(db, budget)["overall"]["percent_used"] if budget else None

    return {
        "month": month,
        "income_received": income,
        "expenses_paid": expenses,
        "net": income - expenses,
        "balances_total": Decimal(str(active_balance_total(db, workspace_id))),
        "safe_to_spend": safe_to_spend(db, workspace_id, reserve),
        "expense_by_category": [
            {"category_id": str(cid), "total": Decimal(str(amt))}
            for cid, amt in paid_totals_by_category(db, workspace_id, start, end)
        ],
        "budget_overall_percent": budget_pct,
        "recent": _recent(db, workspace_id),
    }
