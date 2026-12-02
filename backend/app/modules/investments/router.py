import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.investments.repository import get_investment, list_investments
from app.modules.investments.schemas import (
    InvestmentCreateIn, InvestmentOut, InvestmentSummaryOut, InvestmentUpdateIn,
)
from app.modules.investments.service import (
    close_investment, create_investment, fd_projected_maturity,
    investments_summary, update_investment,
)

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/investments", tags=["investments"])


def _inv_or_404(db, inv_id, workspace_id):
    inv = get_investment(db, inv_id, workspace_id)
    if not inv:
        raise api_error(404, "investment_not_found", "Investment not found")
    return inv


def _inv_out(inv):
    data = InvestmentOut.model_validate(inv).model_dump()
    data["projected_maturity"] = fd_projected_maturity(inv)
    return data


@router.get("/summary", response_model=InvestmentSummaryOut)
def summary_route(
    workspace_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    return investments_summary(db, workspace_id)


@router.get("", response_model=list[InvestmentOut])
def list_route(
    workspace_id: uuid.UUID,
    investment_type: str | None = None,
    status: str | None = None,
    member_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    return [_inv_out(i) for i in list_investments(db, workspace_id, investment_type=investment_type, status=status, member_id=member_id)]


@router.post("", response_model=InvestmentOut, status_code=201)
def create_route(
    workspace_id: uuid.UUID,
    body: InvestmentCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    return _inv_out(create_investment(db, workspace_id, body.model_dump(), user.id))


@router.get("/{inv_id}", response_model=InvestmentOut)
def get_route(
    workspace_id: uuid.UUID,
    inv_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    return _inv_out(_inv_or_404(db, inv_id, workspace_id))


@router.patch("/{inv_id}", response_model=InvestmentOut)
def update_route(
    workspace_id: uuid.UUID,
    inv_id: uuid.UUID,
    body: InvestmentUpdateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    inv = _inv_or_404(db, inv_id, workspace_id)
    return _inv_out(update_investment(db, inv, body.model_dump(exclude_unset=True), user.id))


@router.post("/{inv_id}/close", response_model=InvestmentOut)
def close_route(
    workspace_id: uuid.UUID,
    inv_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    inv = _inv_or_404(db, inv_id, workspace_id)
    return _inv_out(close_investment(db, inv, user.id))
