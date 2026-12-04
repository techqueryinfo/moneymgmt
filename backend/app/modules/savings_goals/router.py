import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.accounts.repository import get_account
from app.modules.auth.dependencies import get_current_user
from app.modules.savings_goals.repository import (
    get_contribution, get_goal, list_contributions, list_goals,
)
from app.modules.savings_goals.schemas import (
    ContributionCreateIn, ContributionOut, GoalCreateIn, GoalOut, GoalUpdateIn,
)
from app.modules.savings_goals.service import (
    complete_goal, create_goal, goal_progress,
    record_contribution, reverse_contribution, update_goal,
)

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/savings-goals", tags=["savings-goals"])


def _goal_or_404(db, goal_id, workspace_id):
    goal = get_goal(db, goal_id, workspace_id)
    if not goal:
        raise api_error(404, "goal_not_found", "Goal not found")
    return goal


def _goal_out(db, goal):
    data = GoalOut.model_validate(goal).model_dump()
    progress = goal_progress(db, goal)
    data.update(progress)
    return data


@router.get("", response_model=list[GoalOut])
def list_goals_route(
    workspace_id: uuid.UUID,
    status: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    return [_goal_out(db, g) for g in list_goals(db, workspace_id, status=status)]


@router.post("", response_model=GoalOut, status_code=201)
def create_goal_route(
    workspace_id: uuid.UUID,
    body: GoalCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    return _goal_out(db, create_goal(db, workspace_id, body.model_dump(), user.id))


@router.get("/{goal_id}", response_model=GoalOut)
def get_goal_route(
    workspace_id: uuid.UUID,
    goal_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    return _goal_out(db, _goal_or_404(db, goal_id, workspace_id))


@router.patch("/{goal_id}", response_model=GoalOut)
def update_goal_route(
    workspace_id: uuid.UUID,
    goal_id: uuid.UUID,
    body: GoalUpdateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    goal = _goal_or_404(db, goal_id, workspace_id)
    return _goal_out(db, update_goal(db, goal, body.model_dump(exclude_unset=True), user.id))


@router.post("/{goal_id}/complete", response_model=GoalOut)
def complete_goal_route(
    workspace_id: uuid.UUID,
    goal_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    goal = _goal_or_404(db, goal_id, workspace_id)
    return _goal_out(db, complete_goal(db, goal, user.id))


@router.post("/{goal_id}/contributions", response_model=ContributionOut, status_code=201)
def record_contribution_route(
    workspace_id: uuid.UUID,
    goal_id: uuid.UUID,
    body: ContributionCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    goal = _goal_or_404(db, goal_id, workspace_id)
    account = get_account(db, workspace_id, body.account_id)
    if not account:
        raise api_error(404, "account_not_found", "Account not found")
    return record_contribution(db, goal, account, body.model_dump(), user.id)


@router.get("/{goal_id}/contributions", response_model=list[ContributionOut])
def list_contributions_route(
    workspace_id: uuid.UUID,
    goal_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    goal = _goal_or_404(db, goal_id, workspace_id)
    return list_contributions(db, goal.id)


@router.post("/{goal_id}/contributions/{contrib_id}/reverse", response_model=ContributionOut)
def reverse_contribution_route(
    workspace_id: uuid.UUID,
    goal_id: uuid.UUID,
    contrib_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    goal = _goal_or_404(db, goal_id, workspace_id)
    contrib = get_contribution(db, contrib_id, goal.id)
    if not contrib:
        raise api_error(404, "contribution_not_found", "Contribution not found")
    account = get_account(db, workspace_id, contrib.account_id)
    return reverse_contribution(db, goal, contrib, account, user.id)
