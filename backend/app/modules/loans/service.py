import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.accounts.repository import get_account
from app.modules.accounts.service import apply_balance_delta
from app.modules.audit.service import record_audit
from app.modules.loans.calculator import amortize_segment, emi_amount
from app.modules.loans.models import (
    Loan,
    LoanBalanceOverride,
    LoanPayment,
    LoanPrepayment,
    LoanRateChange,
)
from app.modules.loans.repository import (
    latest_balance_override,
    list_balance_overrides,
    list_payments,
    list_prepayments,
    list_rate_changes,
)


def calc_outstanding(db: Session, loan: Loan) -> Decimal:
    today = date.today()
    override = latest_balance_override(db, loan.id, today)
    if override:
        anchor_balance = override.balance
        anchor_date = override.effective_date
    else:
        anchor_balance = loan.original_principal
        anchor_date = loan.start_date

    payments = db.query(LoanPayment).filter(
        LoanPayment.loan_id == loan.id,
        LoanPayment.payment_date > anchor_date,
        LoanPayment.status == "recorded",
    ).all()
    prepayments = db.query(LoanPrepayment).filter(
        LoanPrepayment.loan_id == loan.id,
        LoanPrepayment.payment_date > anchor_date,
        LoanPrepayment.status == "recorded",
    ).all()

    principal_paid = sum((p.principal_amount for p in payments), Decimal("0"))
    prepaid = sum((p.amount for p in prepayments), Decimal("0"))
    return max(anchor_balance - principal_paid - prepaid, Decimal("0"))


def loan_schedule(db: Session, loan: Loan) -> dict:
    rate_changes = list_rate_changes(db, loan.id)
    segments = []
    running_balance = calc_outstanding(db, loan)
    current_rate = loan.current_rate
    # Build segments from rate changes history
    # Each rate change creates a new segment boundary
    # We use the original rate for the first segment
    if rate_changes:
        rates_with_dates = [(loan.start_date, loan.current_rate)]
        for rc in rate_changes:
            rates_with_dates.append((rc.effective_date, rc.new_rate))
        # For simplicity, compute remaining months per segment proportionally
        total_months = loan.tenure_months
        for i, (seg_date, seg_rate) in enumerate(rates_with_dates):
            is_last = (i == len(rates_with_dates) - 1)
            remaining = total_months - (total_months // len(rates_with_dates)) * i
            if is_last:
                seg_months = remaining
            else:
                seg_months = total_months // len(rates_with_dates)
            override = latest_balance_override(db, loan.id, seg_date)
            seg_opening = override.balance if override else running_balance
            seg_emi = emi_amount(seg_opening, seg_rate, seg_months)
            rows = amortize_segment(seg_opening, seg_rate, seg_emi, seg_months)
            segments.append({
                "rate": float(seg_rate),
                "from_date": str(seg_date),
                "emi": float(seg_emi),
                "rows": rows,
            })
            if rows:
                running_balance = rows[-1]["closing_balance"]
    else:
        seg_emi = loan.emi_amount or emi_amount(running_balance, loan.current_rate, loan.tenure_months)
        rows = amortize_segment(running_balance, loan.current_rate, seg_emi, loan.tenure_months)
        segments.append({
            "rate": float(loan.current_rate),
            "from_date": str(loan.start_date),
            "emi": float(seg_emi),
            "rows": rows,
        })

    return {
        "segments": segments,
        "is_estimate": True,
        "warning": "Calculated estimate — your lender's statement is authoritative",
    }


def create_loan(db: Session, workspace_id: uuid.UUID, data: dict, actor_id: uuid.UUID) -> Loan:
    principal = Decimal(str(data["original_principal"]))
    calc_emi = None
    if data.get("emi_amount"):
        calc_emi = Decimal(str(data["emi_amount"]))
    elif data.get("current_rate") and data.get("tenure_months"):
        calc_emi = emi_amount(principal, Decimal(str(data["current_rate"])), data["tenure_months"])

    loan = Loan(
        workspace_id=workspace_id,
        member_id=data.get("member_id"),
        lender=data["lender"],
        loan_name=data["loan_name"],
        loan_type=data["loan_type"],
        reference_number=data.get("reference_number"),
        original_principal=principal,
        disbursed_amount=data.get("disbursed_amount"),
        current_rate=Decimal(str(data["current_rate"])),
        rate_type=data["rate_type"],
        tenure_months=data["tenure_months"],
        start_date=data["start_date"],
        first_emi_date=data.get("first_emi_date"),
        emi_due_day=data.get("emi_due_day"),
        emi_amount=calc_emi,
        processing_fee=data.get("processing_fee"),
        outstanding_principal=principal,
        status="active",
        notes=data.get("notes"),
    )
    db.add(loan)
    db.flush()
    record_audit(db, workspace_id, actor_id, "loan", loan.id, "create", {})
    db.commit()
    db.refresh(loan)
    return loan


def update_loan(db: Session, loan: Loan, data: dict, actor_id: uuid.UUID) -> Loan:
    for field in ("lender", "loan_name", "loan_type", "reference_number", "rate_type",
                  "emi_due_day", "processing_fee", "notes", "member_id"):
        if field in data and data[field] is not None:
            setattr(loan, field, data[field])
    db.flush()
    record_audit(db, loan.workspace_id, actor_id, "loan", loan.id, "update", {})
    db.commit()
    db.refresh(loan)
    return loan


def close_loan(db: Session, loan: Loan, actor_id: uuid.UUID) -> Loan:
    loan.status = "closed"
    db.flush()
    record_audit(db, loan.workspace_id, actor_id, "loan", loan.id, "close", {})
    db.commit()
    db.refresh(loan)
    return loan


def record_payment(
    db: Session, loan: Loan, account, data: dict, actor_id: uuid.UUID
) -> LoanPayment:
    if loan.status == "closed":
        raise api_error(409, "loan_closed", "Cannot record payment on a closed loan")
    payment = LoanPayment(
        loan_id=loan.id,
        workspace_id=loan.workspace_id,
        account_id=account.id,
        payment_date=data["payment_date"],
        total_amount=Decimal(str(data["total_amount"])),
        principal_amount=Decimal(str(data["principal_amount"])),
        interest_amount=Decimal(str(data["interest_amount"])),
        status="recorded",
        notes=data.get("notes"),
    )
    db.add(payment)
    db.flush()
    apply_balance_delta(
        db, account, -payment.total_amount, payment.payment_date,
        "loan_payment", note=f"EMI: {loan.loan_name}",
        ref_type="loan_payment", ref_id=payment.id,
    )
    record_audit(db, loan.workspace_id, actor_id, "loan", loan.id, "pay", {})
    loan.outstanding_principal = calc_outstanding(db, loan)
    db.commit()
    db.refresh(payment)
    return payment


def reverse_payment(
    db: Session, loan: Loan, payment: LoanPayment, account, actor_id: uuid.UUID
) -> LoanPayment:
    if payment.status == "reversed":
        raise api_error(409, "already_reversed", "Payment already reversed")
    payment.status = "reversed"
    db.flush()
    apply_balance_delta(
        db, account, payment.total_amount, payment.payment_date,
        "loan_pay_rev", note=f"Reversal: {loan.loan_name}",
        ref_type="loan_payment", ref_id=payment.id,
    )
    record_audit(db, loan.workspace_id, actor_id, "loan", loan.id, "pay_reverse", {})
    loan.outstanding_principal = calc_outstanding(db, loan)
    db.commit()
    db.refresh(payment)
    return payment


def record_prepayment(
    db: Session, loan: Loan, account, data: dict, actor_id: uuid.UUID
) -> LoanPrepayment:
    if loan.status == "closed":
        raise api_error(409, "loan_closed", "Cannot record prepayment on a closed loan")
    prepayment = LoanPrepayment(
        loan_id=loan.id,
        workspace_id=loan.workspace_id,
        account_id=account.id,
        payment_date=data["payment_date"],
        amount=Decimal(str(data["amount"])),
        status="recorded",
        notes=data.get("notes"),
    )
    db.add(prepayment)
    db.flush()
    apply_balance_delta(
        db, account, -prepayment.amount, prepayment.payment_date,
        "loan_prepay", note=f"Prepayment: {loan.loan_name}",
        ref_type="loan_prepayment", ref_id=prepayment.id,
    )
    record_audit(db, loan.workspace_id, actor_id, "loan", loan.id, "prepay", {})
    loan.outstanding_principal = calc_outstanding(db, loan)
    db.commit()
    db.refresh(prepayment)
    return prepayment


def reverse_prepayment(
    db: Session, loan: Loan, prepayment: LoanPrepayment, account, actor_id: uuid.UUID
) -> LoanPrepayment:
    if prepayment.status == "reversed":
        raise api_error(409, "already_reversed", "Prepayment already reversed")
    prepayment.status = "reversed"
    db.flush()
    apply_balance_delta(
        db, account, prepayment.amount, prepayment.payment_date,
        "loan_pre_rev", note=f"Prepayment reversal: {loan.loan_name}",
        ref_type="loan_prepayment", ref_id=prepayment.id,
    )
    record_audit(db, loan.workspace_id, actor_id, "loan", loan.id, "prepay_reverse", {})
    loan.outstanding_principal = calc_outstanding(db, loan)
    db.commit()
    db.refresh(prepayment)
    return prepayment


def record_rate_change(
    db: Session, loan: Loan, data: dict, actor_id: uuid.UUID
) -> LoanRateChange:
    rc = LoanRateChange(
        loan_id=loan.id,
        workspace_id=loan.workspace_id,
        old_rate=Decimal(str(data["old_rate"])),
        new_rate=Decimal(str(data["new_rate"])),
        effective_date=data["effective_date"],
        notes=data.get("notes"),
    )
    db.add(rc)
    loan.current_rate = rc.new_rate
    db.flush()
    record_audit(db, loan.workspace_id, actor_id, "loan", loan.id, "rate_change", {})
    db.commit()
    db.refresh(rc)
    return rc


def record_balance_override(
    db: Session, loan: Loan, data: dict, actor_id: uuid.UUID
) -> LoanBalanceOverride:
    override = LoanBalanceOverride(
        loan_id=loan.id,
        workspace_id=loan.workspace_id,
        effective_date=data["effective_date"],
        balance=Decimal(str(data["balance"])),
        source=data.get("source"),
        notes=data.get("notes"),
    )
    db.add(override)
    db.flush()
    loan.outstanding_principal = calc_outstanding(db, loan)
    record_audit(db, loan.workspace_id, actor_id, "loan", loan.id, "bal_override", {})
    db.commit()
    db.refresh(override)
    return override
