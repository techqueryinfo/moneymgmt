import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.calendar.service import upcoming_events

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/calendar", tags=["calendar"])


@router.get("/events")
def calendar_events(
    workspace_id: uuid.UUID,
    months: int = 3,
    event_type: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    months = max(1, min(12, months))
    return upcoming_events(db, workspace_id, months=months, event_type=event_type)
