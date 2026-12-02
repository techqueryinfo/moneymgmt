import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.accounts.repository import get_account
from app.modules.auth.dependencies import get_current_user
from app.modules.insurance.repository import (
    get_policy,
    get_policy_payment,
    list_policies,
    list_policy_payments,
)
from app.modules.insurance.schemas import (
    CoverageSummaryOut,
    PolicyCreateIn,
    PolicyOut,
    PolicyPaymentCreateIn,
    PolicyPaymentOut,
    PolicyUpdateIn,
)
from app.modules.insurance.service import (
    archive_policy,
    coverage_summary,
    create_policy,
    record_premium,
    reverse_premium,
    update_policy,
)

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/insurance", tags=["insurance"])


def _get_policy_or_404(db, policy_id, workspace_id):
    policy = get_policy(db, policy_id, workspace_id)
    if not policy:
        raise api_error(404, "policy_not_found", "Policy not found")
    return policy


@router.get("/summary", response_model=CoverageSummaryOut)
def coverage_summary_route(
    workspace_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    return coverage_summary(db, workspace_id)


@router.get("", response_model=list[PolicyOut])
def list_policies_route(
    workspace_id: uuid.UUID,
    status: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    return list_policies(db, workspace_id, status=status)


@router.post("", response_model=PolicyOut, status_code=201)
def create_policy_route(
    workspace_id: uuid.UUID,
    body: PolicyCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    return create_policy(db, workspace_id, body.model_dump(), user.id)


@router.get("/{policy_id}", response_model=PolicyOut)
def get_policy_route(
    workspace_id: uuid.UUID,
    policy_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    return _get_policy_or_404(db, policy_id, workspace_id)


@router.patch("/{policy_id}", response_model=PolicyOut)
def update_policy_route(
    workspace_id: uuid.UUID,
    policy_id: uuid.UUID,
    body: PolicyUpdateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    policy = _get_policy_or_404(db, policy_id, workspace_id)
    return update_policy(db, policy, body.model_dump(exclude_unset=True), user.id)


@router.post("/{policy_id}/archive", response_model=PolicyOut)
def archive_policy_route(
    workspace_id: uuid.UUID,
    policy_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    policy = _get_policy_or_404(db, policy_id, workspace_id)
    return archive_policy(db, policy, user.id)


@router.post("/{policy_id}/payments", response_model=PolicyPaymentOut, status_code=201)
def record_premium_route(
    workspace_id: uuid.UUID,
    policy_id: uuid.UUID,
    body: PolicyPaymentCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    policy = _get_policy_or_404(db, policy_id, workspace_id)
    account = get_account(db, workspace_id, body.account_id)
    if not account:
        raise api_error(404, "account_not_found", "Account not found")
    return record_premium(db, policy, account, body.model_dump(), user.id)


@router.get("/{policy_id}/payments", response_model=list[PolicyPaymentOut])
def list_payments_route(
    workspace_id: uuid.UUID,
    policy_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    policy = _get_policy_or_404(db, policy_id, workspace_id)
    return list_policy_payments(db, policy.id)


@router.post("/{policy_id}/payments/{payment_id}/reverse", response_model=PolicyPaymentOut)
def reverse_premium_route(
    workspace_id: uuid.UUID,
    policy_id: uuid.UUID,
    payment_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    policy = _get_policy_or_404(db, policy_id, workspace_id)
    payment = get_policy_payment(db, payment_id, policy_id)
    if not payment:
        raise api_error(404, "payment_not_found", "Payment not found")
    account = get_account(db, workspace_id, payment.account_id)
    return reverse_premium(db, policy, payment, account, user.id)
