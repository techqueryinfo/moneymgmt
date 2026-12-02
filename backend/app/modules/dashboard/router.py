import uuid
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.dashboard.schemas import SummaryOut
from app.modules.dashboard.service import summary
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=SummaryOut)
def dashboard_summary(
    workspace_id: uuid.UUID,
    month: str | None = None,
    reserve: Decimal = Decimal("0"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    if month is None:
        month = date.today().strftime("%Y-%m")
    return summary(db, workspace_id, month, reserve)
