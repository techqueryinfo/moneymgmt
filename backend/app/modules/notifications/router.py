import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.notifications.schemas import AlertOut, DismissIn
from app.modules.notifications.service import dismiss_alert, generate_alerts
from app.modules.users.models import User

router = APIRouter(
    prefix="/api/v1/workspaces/{workspace_id}/notifications", tags=["notifications"]
)


@router.get("", response_model=list[AlertOut])
def list_alerts(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return generate_alerts(db, workspace_id, user.id)


@router.post("/dismiss", status_code=status.HTTP_204_NO_CONTENT)
def dismiss(
    workspace_id: uuid.UUID,
    body: DismissIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    dismiss_alert(db, workspace_id, user.id, body.alert_key)
