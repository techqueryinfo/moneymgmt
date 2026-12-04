import uuid
from datetime import date
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.accounts.repository import list_accounts
from app.modules.budgets.repository import list_budgets
from app.modules.budgets.service import compute_budget
from app.modules.expenses.repository import paid_total, paid_totals_by_category
from app.modules.income.queries import received_by_type, received_total
from app.modules.investments.repository import list_investments
from app.modules.loans.models import LoanPayment, LoanPrepayment
from app.modules.loans.repository import list_loans
from app.modules.mutual_funds.repository import list_folios, list_transactions
from app.modules.mutual_funds.service import folio_current_value as mf_folio_value
from app.shared.periods import period_bounds

_MF_PURCHASE_TYPES = {"purchase", "switch_in"}
_MF_REDEEM_TYPES = {"redemption", "switch_out"}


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


def income_expense_trend(db: Session, workspace_id: uuid.UUID, months: int) -> dict:
    today = date.today()
    items = []
    for i in range(months - 1, -1, -1):
        anchor = date(today.year, today.month, 1) - relativedelta(months=i)
        start, end = period_bounds("month", anchor)
        income = Decimal(str(received_total(db, workspace_id, start, end)))
        expenses = Decimal(str(paid_total(db, workspace_id, start, end)))
        items.append({
            "month": start.strftime("%Y-%m"),
            "income": income,
            "expenses": expenses,
            "net": income - expenses,
        })
    return {"months": items}


def loan_summary(db: Session, workspace_id: uuid.UUID) -> dict:
    loans = list_loans(db, workspace_id)
    items = []
    for loan in loans:
        payments = db.execute(
            select(LoanPayment).where(
                LoanPayment.loan_id == loan.id,
                LoanPayment.status != "reversed",
            )
        ).scalars().all()
        prepayments = db.execute(
            select(LoanPrepayment).where(
                LoanPrepayment.loan_id == loan.id,
                LoanPrepayment.status != "reversed",
            )
        ).scalars().all()

        total_paid = sum((p.total_amount for p in payments), Decimal("0"))
        principal_paid = sum((p.principal_amount for p in payments), Decimal("0"))
        interest_paid = sum((p.interest_amount for p in payments), Decimal("0"))
        prepaid = sum((p.amount for p in prepayments), Decimal("0"))

        total_principal_repaid = principal_paid + prepaid
        pct = (
            (total_principal_repaid / loan.original_principal * 100).quantize(Decimal("0.01"))
            if loan.original_principal > 0
            else Decimal("0")
        )
        items.append({
            "loan_id": str(loan.id),
            "loan_name": loan.loan_name,
            "lender": loan.lender,
            "loan_type": loan.loan_type,
            "status": loan.status,
            "original_principal": loan.original_principal,
            "outstanding_principal": loan.outstanding_principal,
            "total_paid": total_paid,
            "principal_paid": principal_paid,
            "interest_paid": interest_paid,
            "prepaid_principal": prepaid,
            "total_principal_repaid": total_principal_repaid,
            "repayment_pct": pct,
        })
    total_outstanding = sum((i["outstanding_principal"] for i in items), Decimal("0"))
    total_interest_paid = sum((i["interest_paid"] for i in items), Decimal("0"))
    return {
        "loans": items,
        "total_outstanding": total_outstanding,
        "total_interest_paid": total_interest_paid,
    }


def investment_portfolio(db: Session, workspace_id: uuid.UUID) -> dict:
    by_type: dict[str, dict] = {}

    # Regular investments
    invs = list_investments(db, workspace_id)
    for inv in invs:
        if inv.status in ("redeemed", "closed"):
            continue
        t = inv.investment_type
        if t not in by_type:
            by_type[t] = {
                "investment_type": t,
                "count": 0,
                "total_invested": Decimal("0"),
                "total_current_value": Decimal("0"),
            }
        by_type[t]["count"] += 1
        by_type[t]["total_invested"] += inv.invested_amount
        by_type[t]["total_current_value"] += inv.current_value

    # MF folios
    folios = list_folios(db, workspace_id, status="active")
    for folio in folios:
        txns = list_transactions(db, folio.id)
        invested = Decimal("0")
        redeemed = Decimal("0")
        for txn in txns:
            if txn.status != "recorded":
                continue
            if txn.transaction_type in _MF_PURCHASE_TYPES:
                invested += txn.amount
            elif txn.transaction_type in _MF_REDEEM_TYPES:
                redeemed += txn.amount
        net_invested = invested - redeemed

        current_val = mf_folio_value(db, folio.id)
        if current_val is None:
            current_val = net_invested

        t = "mutual_fund"
        if t not in by_type:
            by_type[t] = {
                "investment_type": t,
                "count": 0,
                "total_invested": Decimal("0"),
                "total_current_value": Decimal("0"),
            }
        by_type[t]["count"] += 1
        by_type[t]["total_invested"] += net_invested
        by_type[t]["total_current_value"] += current_val

    result_by_type = []
    for entry in by_type.values():
        invested = entry["total_invested"]
        current = entry["total_current_value"]
        gain = current - invested
        gain_pct = (gain / invested * 100).quantize(Decimal("0.01")) if invested > 0 else Decimal("0")
        result_by_type.append({
            **entry,
            "gain_loss": gain,
            "gain_pct": gain_pct,
        })

    total_invested = sum((e["total_invested"] for e in result_by_type), Decimal("0"))
    total_current = sum((e["total_current_value"] for e in result_by_type), Decimal("0"))
    total_gain = total_current - total_invested
    total_gain_pct = (
        (total_gain / total_invested * 100).quantize(Decimal("0.01"))
        if total_invested > 0
        else Decimal("0")
    )
    return {
        "by_type": result_by_type,
        "total_invested": total_invested,
        "total_current_value": total_current,
        "total_gain_loss": total_gain,
        "total_gain_pct": total_gain_pct,
    }


def budget_vs_actual(db: Session, workspace_id: uuid.UUID) -> dict:
    budgets = list_budgets(db, workspace_id, status="active")
    result = []
    for budget in budgets:
        computed = compute_budget(db, budget)
        result.append({
            "budget_id": str(budget.id),
            "budget_name": budget.name,
            "period_type": budget.period_type,
            "period_start": budget.period_start.isoformat(),
            "overall": computed["overall"],
            "categories": computed["categories"],
        })
    return {"budgets": result}


def net_worth_trend(db: Session, workspace_id: uuid.UUID, months: int) -> dict:
    today = date.today()
    points = []
    for i in range(months - 1, -1, -1):
        anchor = date(today.year, today.month, 1) - relativedelta(months=i)
        month_label = anchor.strftime("%Y-%m")

        accounts_total = sum(
            (a.current_balance for a in list_accounts(db, workspace_id)),
            Decimal("0"),
        ) if i == 0 else Decimal("0")

        invs = list_investments(db, workspace_id)
        inv_total = sum(
            (inv.current_value for inv in invs if inv.status in ("active", "matured")),
            Decimal("0"),
        )

        mf_total = Decimal("0")
        for folio in list_folios(db, workspace_id, status="active"):
            val = mf_folio_value(db, folio.id)
            if val is not None:
                mf_total += val

        loans = list_loans(db, workspace_id, status="active")
        liabilities = sum((l.outstanding_principal for l in loans), Decimal("0"))

        # Only compute live values for the current month;
        # for past months use account balance as approximation
        assets = accounts_total + inv_total + mf_total
        net_worth = assets - liabilities
        points.append({
            "month": month_label,
            "assets": assets,
            "liabilities": liabilities,
            "net_worth": net_worth,
        })
    return {"points": points}
