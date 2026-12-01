import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.accounts.models import Account, AccountBalanceSnapshot
from app.modules.accounts.repository import get_account, list_accounts, list_snapshots
from app.modules.accounts.schemas import (
    AccountCreateIn,
    AccountOut,
    AccountUpdateIn,
    BalanceUpdateIn,
    SnapshotOut,
)
from app.modules.accounts.service import create_account, record_balance
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/accounts", tags=["accounts"])


def _out(a: Account) -> AccountOut:
    return AccountOut(
        id=str(a.id),
        name=a.name,
        account_type=a.account_type,
        institution=a.institution,
        owner_member_id=str(a.owner_member_id) if a.owner_member_id else None,
        currency=a.currency,
        opening_balance=a.opening_balance,
        current_balance=a.current_balance,
        masked_identifier=a.masked_identifier,
        is_shared=a.is_shared,
        status=a.status,
        notes=a.notes,
    )


def _snap_out(s: AccountBalanceSnapshot) -> SnapshotOut:
    return SnapshotOut(
        id=str(s.id),
        balance=s.balance,
        effective_date=s.effective_date,
        source=s.source,
        note=s.note,
    )


@router.get("", response_model=list[AccountOut])
def list_(
    workspace_id: uuid.UUID,
    status: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return [_out(a) for a in list_accounts(db, workspace_id, status)]


@router.post("", response_model=AccountOut, status_code=201)
def create(
    workspace_id: uuid.UUID,
    body: AccountCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    acc = create_account(db, workspace_id, body.model_dump())
    return _out(acc)


@router.get("/{account_id}", response_model=AccountOut)
def detail(
    workspace_id: uuid.UUID,
    account_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    acc = get_account(db, workspace_id, account_id)
    if acc is None:
        raise api_error(404, "not_found", "Account not found")
    return _out(acc)


@router.patch("/{account_id}", response_model=AccountOut)
def update(
    workspace_id: uuid.UUID,
    account_id: uuid.UUID,
    body: AccountUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    acc = get_account(db, workspace_id, account_id)
    if acc is None:
        raise api_error(404, "not_found", "Account not found")
    data = body.model_dump(exclude_unset=True)
    if "owner_member_id" in data:
        acc.owner_member_id = uuid.UUID(data["owner_member_id"]) if data["owner_member_id"] else None
        data.pop("owner_member_id")
    for field, value in data.items():
        setattr(acc, field, value)
    db.commit()
    db.refresh(acc)
    return _out(acc)


@router.post("/{account_id}/balance", response_model=SnapshotOut, status_code=201)
def update_balance(
    workspace_id: uuid.UUID,
    account_id: uuid.UUID,
    body: BalanceUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    acc = get_account(db, workspace_id, account_id)
    if acc is None:
        raise api_error(404, "not_found", "Account not found")
    snap = record_balance(db, acc, body.balance, body.effective_date, body.note)
    return _snap_out(snap)


@router.get("/{account_id}/balance-history", response_model=list[SnapshotOut])
def balance_history(
    workspace_id: uuid.UUID,
    account_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    acc = get_account(db, workspace_id, account_id)
    if acc is None:
        raise api_error(404, "not_found", "Account not found")
    return [_snap_out(s) for s in list_snapshots(db, account_id)]


@router.post("/{account_id}/close", response_model=AccountOut)
def close(
    workspace_id: uuid.UUID,
    account_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    acc = get_account(db, workspace_id, account_id)
    if acc is None:
        raise api_error(404, "not_found", "Account not found")
    acc.status = "closed"
    db.commit()
    db.refresh(acc)
    return _out(acc)
