import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.modules.loans.models import (
    Loan,
    LoanBalanceOverride,
    LoanPayment,
    LoanPrepayment,
    LoanRateChange,
)


def get_loan(db: Session, loan_id: uuid.UUID, workspace_id: uuid.UUID) -> Loan | None:
    return db.query(Loan).filter_by(id=loan_id, workspace_id=workspace_id).first()


def list_loans(db: Session, workspace_id: uuid.UUID, status: str | None = None) -> list[Loan]:
    q = db.query(Loan).filter_by(workspace_id=workspace_id)
    if status:
        q = q.filter(Loan.status == status)
    return q.order_by(Loan.created_at.desc()).all()


def get_payment(db: Session, payment_id: uuid.UUID, loan_id: uuid.UUID) -> LoanPayment | None:
    return db.query(LoanPayment).filter_by(id=payment_id, loan_id=loan_id).first()


def list_payments(db: Session, loan_id: uuid.UUID) -> list[LoanPayment]:
    return db.query(LoanPayment).filter_by(loan_id=loan_id).order_by(LoanPayment.payment_date.desc()).all()


def get_prepayment(db: Session, prepayment_id: uuid.UUID, loan_id: uuid.UUID) -> LoanPrepayment | None:
    return db.query(LoanPrepayment).filter_by(id=prepayment_id, loan_id=loan_id).first()


def list_prepayments(db: Session, loan_id: uuid.UUID) -> list[LoanPrepayment]:
    return db.query(LoanPrepayment).filter_by(loan_id=loan_id).order_by(LoanPrepayment.payment_date.desc()).all()


def list_rate_changes(db: Session, loan_id: uuid.UUID) -> list[LoanRateChange]:
    return db.query(LoanRateChange).filter_by(loan_id=loan_id).order_by(LoanRateChange.effective_date.asc()).all()


def list_balance_overrides(db: Session, loan_id: uuid.UUID) -> list[LoanBalanceOverride]:
    return db.query(LoanBalanceOverride).filter_by(loan_id=loan_id).order_by(LoanBalanceOverride.effective_date.desc()).all()


def latest_balance_override(
    db: Session, loan_id: uuid.UUID, as_of_date: date
) -> LoanBalanceOverride | None:
    return (
        db.query(LoanBalanceOverride)
        .filter(
            LoanBalanceOverride.loan_id == loan_id,
            LoanBalanceOverride.effective_date <= as_of_date,
        )
        .order_by(LoanBalanceOverride.effective_date.desc())
        .first()
    )
