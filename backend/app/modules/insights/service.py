import uuid
from datetime import date
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from sqlalchemy.orm import Session

from app.modules.expenses.repository import paid_total, paid_totals_by_category
from app.modules.income.queries import received_total
from app.shared.periods import period_bounds


def spending_insights(db: Session, workspace_id: uuid.UUID) -> dict:
    today = date.today()
    cur_start, cur_end = period_bounds("month", today)
    prev_anchor = date(today.year, today.month, 1) - relativedelta(months=1)
    prev_start, prev_end = period_bounds("month", prev_anchor)

    cur_expenses = Decimal(str(paid_total(db, workspace_id, cur_start, cur_end)))
    prev_expenses = Decimal(str(paid_total(db, workspace_id, prev_start, prev_end)))
    cur_income = Decimal(str(received_total(db, workspace_id, cur_start, cur_end)))
    prev_income = Decimal(str(received_total(db, workspace_id, prev_start, prev_end)))

    # Month-over-month change
    if prev_expenses > 0:
        mom_change_pct = ((cur_expenses - prev_expenses) / prev_expenses * 100).quantize(Decimal("0.01"))
    else:
        mom_change_pct = Decimal("0")

    # Savings rate (current month)
    savings_rate = (
        ((cur_income - cur_expenses) / cur_income * 100).quantize(Decimal("0.01"))
        if cur_income > 0
        else Decimal("0")
    )

    # Top spending categories (current month)
    cur_by_cat = paid_totals_by_category(db, workspace_id, cur_start, cur_end)
    top_categories = sorted(
        [{"category_id": str(cid), "total": Decimal(str(amt))} for cid, amt in cur_by_cat],
        key=lambda x: x["total"],
        reverse=True,
    )[:5]

    # 6-month trend
    trend = []
    for i in range(5, -1, -1):
        anchor = date(today.year, today.month, 1) - relativedelta(months=i)
        s, e = period_bounds("month", anchor)
        inc = Decimal(str(received_total(db, workspace_id, s, e)))
        exp = Decimal(str(paid_total(db, workspace_id, s, e)))
        trend.append({
            "month": anchor.strftime("%Y-%m"),
            "income": inc,
            "expenses": exp,
            "savings": inc - exp,
            "savings_rate": ((inc - exp) / inc * 100).quantize(Decimal("0.01")) if inc > 0 else Decimal("0"),
        })

    # Average monthly expenses over the last 6 months (excluding current)
    past_5 = [t["expenses"] for t in trend[:-1]]
    avg_monthly_expenses = (
        (sum(past_5, Decimal("0")) / len(past_5)).quantize(Decimal("0.01"))
        if past_5
        else Decimal("0")
    )

    # Flag: unusual spend (current month > 120% of 5-month average)
    unusual_spend = (
        cur_expenses > avg_monthly_expenses * Decimal("1.2")
        and avg_monthly_expenses > 0
    )

    return {
        "current_month": cur_start.strftime("%Y-%m"),
        "current_income": cur_income,
        "current_expenses": cur_expenses,
        "savings_rate": savings_rate,
        "mom_change_pct": mom_change_pct,
        "avg_monthly_expenses": avg_monthly_expenses,
        "unusual_spend_flag": unusual_spend,
        "top_categories": top_categories,
        "trend": trend,
    }
