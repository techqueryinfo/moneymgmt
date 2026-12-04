import uuid

from fastapi import APIRouter, Depends, Query, UploadFile, File
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.import_csv.service import import_expenses, import_income, import_mf_transactions
from app.modules.users.models import User

router = APIRouter(
    prefix="/api/v1/workspaces/{workspace_id}/import", tags=["import"]
)

_MAX_SIZE = 2 * 1024 * 1024  # 2 MB


async def _read_csv(file: UploadFile) -> str:
    content = await file.read()
    if len(content) > _MAX_SIZE:
        raise api_error(413, "file_too_large", "CSV file must be under 2 MB")
    return content.decode("utf-8", errors="replace")


@router.post("/income")
async def import_income_route(
    workspace_id: uuid.UUID,
    file: UploadFile = File(...),
    dry_run: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    csv_text = await _read_csv(file)
    return import_income(db, workspace_id, csv_text, dry_run=dry_run)


@router.post("/expenses")
async def import_expenses_route(
    workspace_id: uuid.UUID,
    file: UploadFile = File(...),
    dry_run: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    csv_text = await _read_csv(file)
    return import_expenses(db, workspace_id, csv_text, dry_run=dry_run)


@router.post("/mf-transactions/{folio_id}")
async def import_mf_transactions_route(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    file: UploadFile = File(...),
    dry_run: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    csv_text = await _read_csv(file)
    return import_mf_transactions(db, workspace_id, folio_id, csv_text, dry_run=dry_run)
