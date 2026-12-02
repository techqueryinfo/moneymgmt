import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.transfers.models import Transfer
from app.modules.transfers.repository import get_transfer, list_transfers
from app.modules.transfers.schemas import TransferCreateIn, TransferOut
from app.modules.transfers.service import create_transfer, reverse_transfer
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/transfers", tags=["transfers"])


def _out(t: Transfer) -> TransferOut:
    return TransferOut(
        id=str(t.id), from_account_id=str(t.from_account_id), to_account_id=str(t.to_account_id),
        amount=t.amount, transfer_date=t.transfer_date, description=t.description, status=t.status,
    )


@router.get("", response_model=list[TransferOut])
def list_(workspace_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    return [_out(t) for t in list_transfers(db, workspace_id)]


@router.post("", response_model=TransferOut, status_code=201)
def create(workspace_id: uuid.UUID, body: TransferCreateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    return _out(create_transfer(db, workspace_id, body.model_dump(), user.id))


@router.get("/{transfer_id}", response_model=TransferOut)
def detail(workspace_id: uuid.UUID, transfer_id: uuid.UUID,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    t = get_transfer(db, workspace_id, transfer_id)
    if t is None:
        raise api_error(404, "not_found", "Transfer not found")
    return _out(t)


@router.post("/{transfer_id}/reverse", response_model=TransferOut)
def reverse(workspace_id: uuid.UUID, transfer_id: uuid.UUID,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    t = get_transfer(db, workspace_id, transfer_id)
    if t is None:
        raise api_error(404, "not_found", "Transfer not found")
    return _out(reverse_transfer(db, t, user.id))
