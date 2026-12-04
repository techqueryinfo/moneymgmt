import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.accounts.service import apply_balance_delta
from app.modules.audit.service import record_audit
from app.modules.savings_goals.models import GoalContribution, SavingsGoal
from app.modules.savings_goals.repository import list_contributions


def goal_progress(db: Session, goal: SavingsGoal) -> dict:
    contribs = list_contributions(db, goal.id)
    contributed = sum(
        (c.amount for c in contribs if c.status == "recorded"), Decimal("0")
    )
    progress_pct = min(contributed / goal.target_amount * 100, Decimal("100")) if goal.target_amount else Decimal("0")
    remaining = max(goal.target_amount - contributed, Decimal("0"))
    days_left = (goal.target_date - date.today()).days
    return {
        "contributed": contributed,
        "progress_pct": progress_pct.quantize(Decimal("0.01")),
        "remaining": remaining,
        "days_left": days_left,
    }


def create_goal(db: Session, workspace_id: uuid.UUID, data: dict, actor_id: uuid.UUID) -> SavingsGoal:
    goal = SavingsGoal(
        workspace_id=workspace_id,
        member_id=data.get("member_id"),
        goal_name=data["goal_name"],
        description=data.get("description"),
        target_amount=Decimal(str(data["target_amount"])),
        target_date=data["target_date"],
        status="active",
        notes=data.get("notes"),
    )
    db.add(goal)
    db.flush()
    record_audit(db, workspace_id, actor_id, "savings_goal", goal.id, "create", {})
    db.commit()
    db.refresh(goal)
    return goal


def update_goal(db: Session, goal: SavingsGoal, data: dict, actor_id: uuid.UUID) -> SavingsGoal:
    for field in ("goal_name", "description", "target_amount", "target_date", "notes"):
        if field in data and data[field] is not None:
            setattr(goal, field, data[field])
    db.flush()
    record_audit(db, goal.workspace_id, actor_id, "savings_goal", goal.id, "update", {})
    db.commit()
    db.refresh(goal)
    return goal


def complete_goal(db: Session, goal: SavingsGoal, actor_id: uuid.UUID) -> SavingsGoal:
    goal.status = "completed"
    db.flush()
    record_audit(db, goal.workspace_id, actor_id, "savings_goal", goal.id, "complete", {})
    db.commit()
    db.refresh(goal)
    return goal


def record_contribution(
    db: Session, goal: SavingsGoal, account, data: dict, actor_id: uuid.UUID
) -> GoalContribution:
    if goal.status != "active":
        raise api_error(409, "goal_not_active", "Cannot contribute to a non-active goal")
    contrib = GoalContribution(
        goal_id=goal.id,
        workspace_id=goal.workspace_id,
        account_id=account.id,
        contribution_date=data["contribution_date"],
        amount=Decimal(str(data["amount"])),
        status="recorded",
        notes=data.get("notes"),
    )
    db.add(contrib)
    db.flush()
    apply_balance_delta(
        db, account, -contrib.amount, contrib.contribution_date,
        "goal_contrib", note=f"Goal: {goal.goal_name}",
        ref_type="goal_contrib", ref_id=contrib.id,
    )
    record_audit(db, goal.workspace_id, actor_id, "savings_goal", goal.id, "contribute", {})
    db.commit()
    db.refresh(contrib)
    return contrib


def reverse_contribution(
    db: Session, goal: SavingsGoal, contrib: GoalContribution, account, actor_id: uuid.UUID
) -> GoalContribution:
    if contrib.status == "reversed":
        raise api_error(409, "already_reversed", "Contribution already reversed")
    contrib.status = "reversed"
    db.flush()
    apply_balance_delta(
        db, account, contrib.amount, contrib.contribution_date,
        "goal_cont_rev", note=f"Goal reversal: {goal.goal_name}",
        ref_type="goal_contrib", ref_id=contrib.id,
    )
    record_audit(db, goal.workspace_id, actor_id, "savings_goal", goal.id, "cont_rev", {})
    db.commit()
    db.refresh(contrib)
    return contrib
