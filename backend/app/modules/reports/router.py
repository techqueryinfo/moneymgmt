import uuid
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.reports.schemas import CashFlowOut
from app.modules.reports.service import cash_flow
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/reports", tags=["reports"])


@router.get("/cash-flow", response_model=CashFlowOut)
def cash_flow_report(
    workspace_id: uuid.UUID,
    period_type: str = "month",
    anchor: date | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return cash_flow(db, workspace_id, period_type, anchor or date.today())
