import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.budgets.models import Budget
from app.modules.budgets.repository import get_budget, list_budgets
from app.modules.budgets.schemas import (
    BudgetCreateIn,
    BudgetLineOut,
    BudgetOut,
    BudgetUpdateIn,
)
from app.modules.budgets.service import compute_budget, create_budget, update_budget
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/budgets", tags=["budgets"])


def _out(db: Session, b: Budget) -> BudgetOut:
    comp = compute_budget(db, b)
    return BudgetOut(
        id=str(b.id), name=b.name, period_type=b.period_type, period_start=b.period_start,
        overall_limit=b.overall_limit, carry_forward=b.carry_forward,
        alert_thresholds=b.alert_thresholds, status=b.status,
        overall=BudgetLineOut(**comp["overall"]),
        categories=[BudgetLineOut(**line) for line in comp["categories"]],
    )


@router.get("", response_model=list[BudgetOut])
def list_(workspace_id: uuid.UUID, status: str | None = None,
          user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    return [_out(db, b) for b in list_budgets(db, workspace_id, status)]


@router.post("", response_model=BudgetOut, status_code=201)
def create(workspace_id: uuid.UUID, body: BudgetCreateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    b = create_budget(db, workspace_id, body.model_dump())
    return _out(db, b)


@router.get("/{budget_id}", response_model=BudgetOut)
def detail(workspace_id: uuid.UUID, budget_id: uuid.UUID,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    b = get_budget(db, workspace_id, budget_id)
    if b is None:
        raise api_error(404, "not_found", "Budget not found")
    return _out(db, b)


@router.patch("/{budget_id}", response_model=BudgetOut)
def update(workspace_id: uuid.UUID, budget_id: uuid.UUID, body: BudgetUpdateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    b = get_budget(db, workspace_id, budget_id)
    if b is None:
        raise api_error(404, "not_found", "Budget not found")
    return _out(db, update_budget(db, b, body.model_dump(exclude_unset=True)))


@router.post("/{budget_id}/archive", response_model=BudgetOut)
def archive(workspace_id: uuid.UUID, budget_id: uuid.UUID,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    b = get_budget(db, workspace_id, budget_id)
    if b is None:
        raise api_error(404, "not_found", "Budget not found")
    b.status = "archived"
    db.commit()
    db.refresh(b)
    return _out(db, b)
