import uuid

from sqlalchemy.orm import Session

from app.modules.savings_goals.models import GoalContribution, SavingsGoal


def get_goal(db: Session, goal_id: uuid.UUID, workspace_id: uuid.UUID) -> SavingsGoal | None:
    return db.query(SavingsGoal).filter_by(id=goal_id, workspace_id=workspace_id).first()


def list_goals(db: Session, workspace_id: uuid.UUID, status: str | None = None) -> list[SavingsGoal]:
    q = db.query(SavingsGoal).filter_by(workspace_id=workspace_id)
    if status:
        q = q.filter(SavingsGoal.status == status)
    return q.order_by(SavingsGoal.created_at.desc()).all()


def get_contribution(db: Session, contrib_id: uuid.UUID, goal_id: uuid.UUID) -> GoalContribution | None:
    return db.query(GoalContribution).filter_by(id=contrib_id, goal_id=goal_id).first()


def list_contributions(db: Session, goal_id: uuid.UUID) -> list[GoalContribution]:
    return db.query(GoalContribution).filter_by(goal_id=goal_id).order_by(GoalContribution.contribution_date.desc()).all()
