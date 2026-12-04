import csv
import io
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.modules.expenses.repository import list_expenses
from app.modules.income.repository import list_income
from app.modules.insurance.repository import list_policies, list_policy_payments
from app.modules.investments.repository import list_investments
from app.modules.loans.repository import list_loans, list_payments
from app.modules.mutual_funds.repository import list_folios, list_transactions
from app.modules.reports.service import income_expense_trend, investment_portfolio


def _csv(rows: list[dict], fieldnames: list[str]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def export_income(
    db: Session,
    workspace_id: uuid.UUID,
    start_date: date | None = None,
    end_date: date | None = None,
) -> str:
    rows = []
    for t in list_income(db, workspace_id):
        d = t.received_date or t.expected_date
        if start_date and d and d < start_date:
            continue
        if end_date and d and d > end_date:
            continue
        rows.append({
            "date": d.isoformat() if d else "",
            "name": t.name,
            "income_type": t.income_type,
            "amount": str(t.amount),
            "status": t.status,
            "notes": t.notes or "",
        })
    return _csv(rows, ["date", "name", "income_type", "amount", "status", "notes"])


def export_expenses(
    db: Session,
    workspace_id: uuid.UUID,
    start_date: date | None = None,
    end_date: date | None = None,
) -> str:
    rows = []
    for e in list_expenses(db, workspace_id):
        if start_date and e.expense_date < start_date:
            continue
        if end_date and e.expense_date > end_date:
            continue
        rows.append({
            "date": e.expense_date.isoformat(),
            "merchant": e.merchant or "",
            "description": e.description or "",
            "amount": str(e.amount),
            "status": e.status,
            "is_shared": str(e.is_shared),
            "notes": "",
        })
    return _csv(rows, ["date", "merchant", "description", "amount", "status", "is_shared", "notes"])


def export_loan_payments(
    db: Session,
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID | None = None,
) -> str:
    loans = list_loans(db, workspace_id)
    rows = []
    for loan in loans:
        if loan_id and loan.id != loan_id:
            continue
        for p in list_payments(db, loan.id):
            if p.status == "reversed":
                continue
            rows.append({
                "date": p.payment_date.isoformat(),
                "loan_name": loan.loan_name,
                "lender": loan.lender,
                "total_amount": str(p.total_amount),
                "principal_amount": str(p.principal_amount),
                "interest_amount": str(p.interest_amount),
                "status": p.status,
                "notes": p.notes or "",
            })
    rows.sort(key=lambda r: r["date"])
    return _csv(rows, ["date", "loan_name", "lender", "total_amount", "principal_amount", "interest_amount", "status", "notes"])


def export_insurance(db: Session, workspace_id: uuid.UUID) -> str:
    rows = []
    for p in list_policies(db, workspace_id):
        rows.append({
            "policy_name": p.policy_name,
            "provider": p.provider,
            "policy_type": p.policy_type,
            "reference_number": p.reference_number or "",
            "premium_amount": str(p.premium_amount),
            "premium_frequency": p.premium_frequency,
            "coverage_amount": str(p.coverage_amount) if p.coverage_amount else "",
            "start_date": p.start_date.isoformat(),
            "end_date": p.end_date.isoformat() if p.end_date else "",
            "status": p.status,
        })
    return _csv(rows, ["policy_name", "provider", "policy_type", "reference_number",
                       "premium_amount", "premium_frequency", "coverage_amount",
                       "start_date", "end_date", "status"])


def export_investments(db: Session, workspace_id: uuid.UUID) -> str:
    rows = []
    for inv in list_investments(db, workspace_id):
        rows.append({
            "investment_name": inv.investment_name,
            "investment_type": inv.investment_type,
            "institution": inv.institution or "",
            "reference_number": inv.reference_number or "",
            "invested_amount": str(inv.invested_amount),
            "current_value": str(inv.current_value),
            "purchase_date": inv.purchase_date.isoformat(),
            "maturity_date": inv.maturity_date.isoformat() if inv.maturity_date else "",
            "interest_rate": str(inv.interest_rate) if inv.interest_rate else "",
            "status": inv.status,
            "notes": inv.notes or "",
        })
    return _csv(rows, ["investment_name", "investment_type", "institution", "reference_number",
                       "invested_amount", "current_value", "purchase_date", "maturity_date",
                       "interest_rate", "status", "notes"])


def export_mf_transactions(
    db: Session,
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID | None = None,
) -> str:
    folios = list_folios(db, workspace_id)
    rows = []
    for folio in folios:
        if folio_id and folio.id != folio_id:
            continue
        for txn in list_transactions(db, folio.id):
            if txn.status == "reversed":
                continue
            rows.append({
                "date": txn.transaction_date.isoformat(),
                "fund_name": folio.fund_name,
                "folio_number": folio.folio_number or "",
                "transaction_type": txn.transaction_type,
                "units": str(txn.units),
                "nav": str(txn.nav),
                "amount": str(txn.amount),
                "notes": txn.notes or "",
            })
    rows.sort(key=lambda r: r["date"])
    return _csv(rows, ["date", "fund_name", "folio_number", "transaction_type", "units", "nav", "amount", "notes"])


def export_income_trend(db: Session, workspace_id: uuid.UUID, months: int) -> str:
    data = income_expense_trend(db, workspace_id, months)
    rows = [
        {
            "month": m["month"],
            "income": str(m["income"]),
            "expenses": str(m["expenses"]),
            "net": str(m["net"]),
        }
        for m in data["months"]
    ]
    return _csv(rows, ["month", "income", "expenses", "net"])


def export_investment_portfolio(db: Session, workspace_id: uuid.UUID) -> str:
    data = investment_portfolio(db, workspace_id)
    rows = [
        {
            "investment_type": t["investment_type"],
            "count": str(t["count"]),
            "total_invested": str(t["total_invested"]),
            "total_current_value": str(t["total_current_value"]),
            "gain_loss": str(t["gain_loss"]),
            "gain_pct": str(t["gain_pct"]),
        }
        for t in data["by_type"]
    ]
    rows.append({
        "investment_type": "TOTAL",
        "count": "",
        "total_invested": str(data["total_invested"]),
        "total_current_value": str(data["total_current_value"]),
        "gain_loss": str(data["total_gain_loss"]),
        "gain_pct": str(data["total_gain_pct"]),
    })
    return _csv(rows, ["investment_type", "count", "total_invested", "total_current_value", "gain_loss", "gain_pct"])
