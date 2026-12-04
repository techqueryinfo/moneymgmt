import calendar
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from sqlalchemy.orm import Session

from app.modules.insurance.repository import list_policies
from app.modules.investments.repository import list_investments
from app.modules.loans.repository import list_loans
from app.modules.mutual_funds.repository import list_sips
from app.modules.savings_goals.repository import list_goals


def _clamp_day(year: int, month: int, day: int) -> date:
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day, last))


def _monthly_occurrences(due_day: int, today: date, horizon: date) -> list[date]:
    dates = []
    cursor = date(today.year, today.month, 1)
    while cursor <= horizon:
        d = _clamp_day(cursor.year, cursor.month, due_day)
        if today <= d <= horizon:
            dates.append(d)
        cursor += relativedelta(months=1)
    return dates


def upcoming_events(
    db: Session,
    workspace_id: uuid.UUID,
    months: int = 3,
    event_type: str | None = None,
) -> dict:
    today = date.today()
    horizon = today + relativedelta(months=months)
    events = []

    # EMI due dates
    if not event_type or event_type == "emi_due":
        for loan in list_loans(db, workspace_id, status="active"):
            if not loan.emi_due_day:
                continue
            for d in _monthly_occurrences(loan.emi_due_day, today, horizon):
                events.append({
                    "event_type": "emi_due",
                    "source_id": loan.id,
                    "name": loan.loan_name,
                    "due_date": d,
                    "days_until": (d - today).days,
                    "amount": loan.emi_amount,
                    "currency": "INR",
                })

    # Insurance premium due dates
    if not event_type or event_type == "insurance_premium":
        for policy in list_policies(db, workspace_id, status="active"):
            if not policy.premium_due_date:
                continue
            for d in _monthly_occurrences(policy.premium_due_date, today, horizon):
                events.append({
                    "event_type": "insurance_premium",
                    "source_id": policy.id,
                    "name": policy.policy_name,
                    "due_date": d,
                    "days_until": (d - today).days,
                    "amount": policy.premium_amount,
                    "currency": "INR",
                })

    # SIP installment dates
    if not event_type or event_type == "sip_installment":
        for folio_sips in _all_active_sips(db, workspace_id):
            sip, fund_name = folio_sips
            if not sip.sip_date:
                continue
            for d in _monthly_occurrences(sip.sip_date, today, horizon):
                events.append({
                    "event_type": "sip_installment",
                    "source_id": sip.id,
                    "name": fund_name,
                    "due_date": d,
                    "days_until": (d - today).days,
                    "amount": sip.amount,
                    "currency": "INR",
                })

    # Savings goal target dates
    if not event_type or event_type == "goal_target":
        for goal in list_goals(db, workspace_id, status="active"):
            if goal.target_date <= horizon:
                events.append({
                    "event_type": "goal_target",
                    "source_id": goal.id,
                    "name": goal.goal_name,
                    "due_date": goal.target_date,
                    "days_until": (goal.target_date - today).days,
                    "amount": goal.target_amount,
                    "currency": "INR",
                })

    # Investment maturity dates
    if not event_type or event_type == "investment_maturity":
        for inv in list_investments(db, workspace_id, status="active"):
            if inv.maturity_date and inv.maturity_date <= horizon:
                events.append({
                    "event_type": "investment_maturity",
                    "source_id": inv.id,
                    "name": inv.investment_name,
                    "due_date": inv.maturity_date,
                    "days_until": (inv.maturity_date - today).days,
                    "amount": inv.invested_amount,
                    "currency": "INR",
                })

    events.sort(key=lambda e: e["due_date"])
    return {
        "events": events,
        "generated_at": datetime.now(timezone.utc),
    }


def _all_active_sips(db: Session, workspace_id: uuid.UUID):
    from app.modules.mutual_funds.models import MutualFundFolio, SIP
    rows = (
        db.query(SIP, MutualFundFolio.fund_name)
        .join(MutualFundFolio, SIP.folio_id == MutualFundFolio.id)
        .filter(
            MutualFundFolio.workspace_id == workspace_id,
            SIP.status == "active",
        )
        .all()
    )
    return rows
