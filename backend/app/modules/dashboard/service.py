import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.modules.accounts.queries import active_balance_total, active_count
from app.modules.accounts.repository import list_accounts
from app.modules.budgets.models import Budget
from app.modules.budgets.service import compute_budget
from app.modules.calendar.service import upcoming_events
from app.modules.expenses.repository import (
    list_expenses,
    paid_total,
    paid_totals_by_category,
    planned_committed_total,
)
from app.modules.income.queries import received_total, upcoming_expected_total
from app.modules.income.repository import list_income
from app.modules.investments.repository import list_investments
from app.modules.loans.repository import list_loans
from app.modules.mutual_funds.repository import list_folios
from app.modules.mutual_funds.service import folio_current_value
from app.modules.reports.service import investment_portfolio
from app.modules.savings_goals.repository import list_contributions, list_goals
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


def _net_worth_snapshot(db: Session, workspace_id: uuid.UUID) -> dict:
    accounts_total = sum(
        (a.current_balance for a in list_accounts(db, workspace_id)), Decimal("0")
    )
    mf_total = Decimal("0")
    for folio in list_folios(db, workspace_id, status="active"):
        val = folio_current_value(db, folio.id)
        if val is not None:
            mf_total += val
    inv_total = sum(
        (i.current_value for i in list_investments(db, workspace_id) if i.status in ("active", "matured")),
        Decimal("0"),
    )
    goals_total = Decimal("0")
    for goal in list_goals(db, workspace_id, status="active"):
        goals_total += sum(
            (c.amount for c in list_contributions(db, goal.id) if c.status == "recorded"),
            Decimal("0"),
        )
    loans_total = sum(
        (loan.outstanding_principal for loan in list_loans(db, workspace_id, status="active")),
        Decimal("0"),
    )
    total_assets = accounts_total + mf_total + inv_total + goals_total
    return {
        "total_assets": total_assets,
        "total_liabilities": loans_total,
        "net_worth": total_assets - loans_total,
    }


def _loans_widget(db: Session, workspace_id: uuid.UUID) -> dict:
    loans = list_loans(db, workspace_id, status="active")
    total_outstanding = sum((l.outstanding_principal for l in loans), Decimal("0"))
    items = [
        {
            "loan_id": str(l.id),
            "loan_name": l.loan_name,
            "outstanding_principal": l.outstanding_principal,
            "original_principal": l.original_principal,
        }
        for l in loans
    ]
    return {"total_outstanding": total_outstanding, "loans": items}


def summary(db: Session, workspace_id: uuid.UUID, month: str, reserve: Decimal) -> dict:
    start, end = period_bounds("month", date.fromisoformat(f"{month}-01"))
    income = Decimal(str(received_total(db, workspace_id, start, end)))
    expenses = Decimal(str(paid_total(db, workspace_id, start, end)))

    budget = db.query(Budget).filter_by(
        workspace_id=workspace_id, period_type="month", period_start=start, status="active"
    ).first()
    budget_pct = compute_budget(db, budget)["overall"]["percent_used"] if budget else None

    events_data = upcoming_events(db, workspace_id, months=1)
    next_events = [
        {
            "event_type": e["event_type"],
            "name": e["name"],
            "due_date": e["due_date"].isoformat(),
            "days_until": e["days_until"],
            "amount": e.get("amount"),
        }
        for e in events_data["events"][:5]
    ]

    portfolio = investment_portfolio(db, workspace_id)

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
        "upcoming_events": next_events,
        "net_worth": _net_worth_snapshot(db, workspace_id),
        "loans_widget": _loans_widget(db, workspace_id),
        "investment_widget": {
            "total_invested": portfolio["total_invested"],
            "total_current_value": portfolio["total_current_value"],
            "total_gain_loss": portfolio["total_gain_loss"],
            "total_gain_pct": portfolio["total_gain_pct"],
        },
    }
