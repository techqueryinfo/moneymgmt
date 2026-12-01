import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace
from app.modules.workspaces.repository import list_workspaces_for_user
from app.modules.workspaces.schemas import WorkspaceCreateIn, WorkspaceOut
from app.modules.workspaces.service import create_workspace

router = APIRouter(prefix="/api/v1/workspaces", tags=["workspaces"])


def _out(ws: Workspace) -> WorkspaceOut:
    return WorkspaceOut(
        id=str(ws.id), name=ws.name, type=ws.type, currency=ws.currency, timezone=ws.timezone
    )


@router.get("", response_model=list[WorkspaceOut])
def list_workspaces(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [_out(w) for w in list_workspaces_for_user(db, user.id)]


@router.post("", response_model=WorkspaceOut, status_code=201)
def create(
    body: WorkspaceCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _out(create_workspace(db, user, body.name, body.type))


@router.get("/{workspace_id}", response_model=WorkspaceOut)
def detail(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    ws = db.get(Workspace, workspace_id)
    return _out(ws)
