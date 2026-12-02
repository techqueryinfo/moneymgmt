import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.accounts.repository import get_account
from app.modules.auth.dependencies import get_current_user
from app.modules.loans.repository import (
    get_loan,
    get_payment,
    get_prepayment,
    list_balance_overrides,
    list_loans,
    list_payments,
    list_prepayments,
    list_rate_changes,
)
from app.modules.loans.schemas import (
    LoanBalanceOverrideCreateIn,
    LoanBalanceOverrideOut,
    LoanCreateIn,
    LoanOut,
    LoanPaymentCreateIn,
    LoanPaymentOut,
    LoanPrepaymentCreateIn,
    LoanPrepaymentOut,
    LoanRateChangeCreateIn,
    LoanRateChangeOut,
    LoanScheduleOut,
    LoanUpdateIn,
)
from app.modules.loans.service import (
    calc_outstanding,
    close_loan,
    create_loan,
    loan_schedule,
    record_balance_override,
    record_payment,
    record_prepayment,
    record_rate_change,
    reverse_payment,
    reverse_prepayment,
    update_loan,
)

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/loans", tags=["loans"])


def _get_loan_or_404(db, loan_id, workspace_id):
    loan = get_loan(db, loan_id, workspace_id)
    if not loan:
        raise api_error(404, "loan_not_found", "Loan not found")
    return loan


@router.get("", response_model=list[LoanOut])
def list_loans_route(
    workspace_id: uuid.UUID,
    status: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    return list_loans(db, workspace_id, status=status)


@router.post("", response_model=LoanOut, status_code=201)
def create_loan_route(
    workspace_id: uuid.UUID,
    body: LoanCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    return create_loan(db, workspace_id, body.model_dump(), user.id)


@router.get("/{loan_id}", response_model=LoanOut)
def get_loan_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    loan.outstanding_principal = calc_outstanding(db, loan)
    return loan


@router.patch("/{loan_id}", response_model=LoanOut)
def update_loan_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    body: LoanUpdateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    return update_loan(db, loan, body.model_dump(exclude_unset=True), user.id)


@router.post("/{loan_id}/close", response_model=LoanOut)
def close_loan_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    return close_loan(db, loan, user.id)


@router.get("/{loan_id}/schedule", response_model=LoanScheduleOut)
def get_schedule_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    return loan_schedule(db, loan)


@router.post("/{loan_id}/payments", response_model=LoanPaymentOut, status_code=201)
def record_payment_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    body: LoanPaymentCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    account = get_account(db, workspace_id, body.account_id)
    if not account:
        raise api_error(404, "account_not_found", "Account not found")
    return record_payment(db, loan, account, body.model_dump(), user.id)


@router.get("/{loan_id}/payments", response_model=list[LoanPaymentOut])
def list_payments_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    return list_payments(db, loan.id)


@router.post("/{loan_id}/payments/{payment_id}/reverse", response_model=LoanPaymentOut)
def reverse_payment_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    payment_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    payment = get_payment(db, payment_id, loan_id)
    if not payment:
        raise api_error(404, "payment_not_found", "Payment not found")
    account = get_account(db, workspace_id, payment.account_id)
    return reverse_payment(db, loan, payment, account, user.id)


@router.post("/{loan_id}/prepayments", response_model=LoanPrepaymentOut, status_code=201)
def record_prepayment_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    body: LoanPrepaymentCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    account = get_account(db, workspace_id, body.account_id)
    if not account:
        raise api_error(404, "account_not_found", "Account not found")
    return record_prepayment(db, loan, account, body.model_dump(), user.id)


@router.post("/{loan_id}/prepayments/{prepayment_id}/reverse", response_model=LoanPrepaymentOut)
def reverse_prepayment_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    prepayment_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    prepayment = get_prepayment(db, prepayment_id, loan_id)
    if not prepayment:
        raise api_error(404, "prepayment_not_found", "Prepayment not found")
    account = get_account(db, workspace_id, prepayment.account_id)
    return reverse_prepayment(db, loan, prepayment, account, user.id)


@router.post("/{loan_id}/rate-changes", response_model=LoanRateChangeOut, status_code=201)
def record_rate_change_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    body: LoanRateChangeCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    return record_rate_change(db, loan, body.model_dump(), user.id)


@router.get("/{loan_id}/rate-changes", response_model=list[LoanRateChangeOut])
def list_rate_changes_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    return list_rate_changes(db, loan.id)


@router.post("/{loan_id}/balance-overrides", response_model=LoanBalanceOverrideOut, status_code=201)
def record_balance_override_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    body: LoanBalanceOverrideCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    return record_balance_override(db, loan, body.model_dump(), user.id)


@router.get("/{loan_id}/balance-overrides", response_model=list[LoanBalanceOverrideOut])
def list_balance_overrides_route(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    loan = _get_loan_or_404(db, loan_id, workspace_id)
    return list_balance_overrides(db, loan.id)
