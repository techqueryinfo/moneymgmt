import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.insights.service import spending_insights
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/insights", tags=["insights"])


@router.get("/spending")
def spending_insights_view(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return spending_insights(db, workspace_id)
