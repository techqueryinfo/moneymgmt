import uuid
from datetime import date, datetime, timezone

from dateutil.relativedelta import relativedelta
from sqlalchemy.orm import Session

from app.modules.budgets.repository import list_budgets
from app.modules.budgets.service import compute_budget
from app.modules.insurance.repository import list_policies
from app.modules.investments.repository import list_investments
from app.modules.loans.repository import list_loans
from app.modules.notifications.models import DismissedNotification
from app.modules.savings_goals.repository import list_goals
from app.modules.savings_goals.service import goal_progress

_EMI_HORIZON_DAYS = 7
_PREMIUM_HORIZON_DAYS = 7
_MATURITY_HORIZON_DAYS = 30
_GOAL_MILESTONES = [50, 75, 100]


def _dismissed_keys(db: Session, workspace_id: uuid.UUID, user_id: uuid.UUID) -> set[str]:
    rows = db.query(DismissedNotification.alert_key).filter_by(
        workspace_id=workspace_id, user_id=user_id
    ).all()
    return {r.alert_key for r in rows}


def generate_alerts(db: Session, workspace_id: uuid.UUID, user_id: uuid.UUID) -> list[dict]:
    today = date.today()
    dismissed = _dismissed_keys(db, workspace_id, user_id)
    alerts = []

    def _add(alert_type, key, title, body, severity, meta=None):
        full_key = f"{alert_type}:{key}"
        if full_key in dismissed:
            return
        alerts.append({
            "alert_key": full_key,
            "alert_type": alert_type,
            "title": title,
            "body": body,
            "severity": severity,
            "meta": meta or {},
        })

    # --- Budget alerts ---
    for budget in list_budgets(db, workspace_id, status="active"):
        result = compute_budget(db, budget)
        overall = result["overall"]
        if overall["limit"] and overall["percent_used"] >= 100:
            _add("budget_over", str(budget.id),
                 f"Budget exceeded: {budget.name}",
                 f"You have spent {overall['percent_used']:.0f}% of your {budget.name} budget.",
                 "critical", {"budget_id": str(budget.id), "percent_used": overall["percent_used"]})
        elif overall["limit"] and overall["percent_used"] >= 90:
            _add("budget_near", str(budget.id),
                 f"Budget almost full: {budget.name}",
                 f"{overall['percent_used']:.0f}% of your {budget.name} budget used.",
                 "warning", {"budget_id": str(budget.id), "percent_used": overall["percent_used"]})

        for cat_line in result["categories"]:
            if not cat_line["limit"]:
                continue
            cat_id = cat_line["category_id"]
            if cat_line["percent_used"] >= 100:
                _add("budget_cat_over", f"{budget.id}:{cat_id}",
                     "Category budget exceeded",
                     f"Category spending is at {cat_line['percent_used']:.0f}% of its limit.",
                     "warning", {"budget_id": str(budget.id), "category_id": cat_id,
                                 "percent_used": cat_line["percent_used"]})

    # --- Upcoming EMI due ---
    for loan in list_loans(db, workspace_id, status="active"):
        if not loan.emi_due_day:
            continue
        import calendar as cal
        last_day = cal.monthrange(today.year, today.month)[1]
        due_this_month = date(today.year, today.month, min(loan.emi_due_day, last_day))
        if 0 <= (due_this_month - today).days <= _EMI_HORIZON_DAYS:
            due_str = due_this_month.isoformat()
            _add("emi_due", f"{loan.id}:{due_str}",
                 f"EMI due soon: {loan.loan_name}",
                 f"EMI of ₹{loan.emi_amount or '—'} is due on {due_str}.",
                 "info", {"loan_id": str(loan.id), "due_date": due_str, "amount": str(loan.emi_amount)})

    # --- Upcoming insurance premium due ---
    for policy in list_policies(db, workspace_id, status="active"):
        if not policy.premium_due_date:
            continue
        last_day = __import__("calendar").monthrange(today.year, today.month)[1]
        due_this_month = date(today.year, today.month, min(policy.premium_due_date, last_day))
        if 0 <= (due_this_month - today).days <= _PREMIUM_HORIZON_DAYS:
            due_str = due_this_month.isoformat()
            _add("premium_due", f"{policy.id}:{due_str}",
                 f"Premium due: {policy.policy_name}",
                 f"Premium of ₹{policy.premium_amount} is due on {due_str}.",
                 "info", {"policy_id": str(policy.id), "due_date": due_str,
                          "amount": str(policy.premium_amount)})
        # Policy expiry warning
        if policy.end_date:
            days_to_expiry = (policy.end_date - today).days
            if 0 <= days_to_expiry <= 30:
                _add("policy_expiring", f"{policy.id}:{policy.end_date.isoformat()}",
                     f"Policy expiring soon: {policy.policy_name}",
                     f"This policy expires on {policy.end_date.isoformat()} ({days_to_expiry} days).",
                     "warning", {"policy_id": str(policy.id), "end_date": policy.end_date.isoformat()})

    # --- Upcoming investment maturity ---
    for inv in list_investments(db, workspace_id):
        if not inv.maturity_date or inv.status != "active":
            continue
        days_to_maturity = (inv.maturity_date - today).days
        if 0 <= days_to_maturity <= _MATURITY_HORIZON_DAYS:
            _add("investment_maturing", f"{inv.id}:{inv.maturity_date.isoformat()}",
                 f"Investment maturing: {inv.investment_name}",
                 f"This investment matures on {inv.maturity_date.isoformat()} ({days_to_maturity} days).",
                 "info", {"investment_id": str(inv.id), "maturity_date": inv.maturity_date.isoformat(),
                          "amount": str(inv.invested_amount)})

    # --- Savings goal milestones ---
    for goal in list_goals(db, workspace_id, status="active"):
        try:
            progress = goal_progress(db, goal)
        except Exception:
            continue
        pct = float(progress["progress_pct"])
        for milestone in _GOAL_MILESTONES:
            if pct >= milestone:
                label = "reached" if milestone == 100 else f"{milestone}% reached"
                _add("goal_milestone", f"{goal.id}:{milestone}",
                     f"Savings goal: {goal.goal_name}",
                     f"You've {label} your savings goal '{goal.goal_name}'!",
                     "success" if milestone == 100 else "info",
                     {"goal_id": str(goal.id), "milestone": milestone, "progress_pct": pct})
                break  # only fire the highest milestone not yet dismissed

    return alerts


def dismiss_alert(
    db: Session,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    alert_key: str,
) -> None:
    existing = db.query(DismissedNotification).filter_by(
        workspace_id=workspace_id, user_id=user_id, alert_key=alert_key
    ).first()
    if existing:
        return
    db.add(DismissedNotification(
        workspace_id=workspace_id,
        user_id=user_id,
        alert_key=alert_key,
    ))
    db.commit()
