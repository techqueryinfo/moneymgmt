import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.accounts.repository import get_account
from app.modules.auth.dependencies import get_current_user
from app.modules.income.models import IncomeSource, IncomeTransaction
from app.modules.income.repository import (
    get_income,
    get_source,
    list_income,
    list_sources,
)
from app.modules.income.schemas import (
    IncomeCreateIn,
    IncomeOut,
    IncomeSourceCreateIn,
    IncomeSourceOut,
    IncomeUpdateIn,
    ReceiveIn,
)
from app.modules.income.service import (
    cancel_income,
    create_income,
    receive_income,
    reverse_income,
)
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/income", tags=["income"])
sources_router = APIRouter(
    prefix="/api/v1/workspaces/{workspace_id}/income-sources", tags=["income"]
)


def _src_out(s: IncomeSource) -> IncomeSourceOut:
    return IncomeSourceOut(
        id=str(s.id), name=s.name, income_type=s.income_type,
        received_by_member_id=str(s.received_by_member_id) if s.received_by_member_id else None,
        default_account_id=str(s.default_account_id) if s.default_account_id else None,
        frequency=s.frequency, status=s.status,
    )


def _out(i: IncomeTransaction) -> IncomeOut:
    return IncomeOut(
        id=str(i.id), name=i.name, income_type=i.income_type, amount=i.amount, currency=i.currency,
        received_by_member_id=str(i.received_by_member_id) if i.received_by_member_id else None,
        account_id=str(i.account_id) if i.account_id else None,
        expected_date=i.expected_date, received_date=i.received_date, status=i.status, notes=i.notes,
    )


@sources_router.get("", response_model=list[IncomeSourceOut])
def list_src(workspace_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    return [_src_out(s) for s in list_sources(db, workspace_id)]


@sources_router.post("", response_model=IncomeSourceOut, status_code=201)
def create_src(workspace_id: uuid.UUID, body: IncomeSourceCreateIn,
               user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    s = IncomeSource(
        workspace_id=workspace_id, name=body.name, income_type=body.income_type,
        received_by_member_id=uuid.UUID(body.received_by_member_id) if body.received_by_member_id else None,
        default_account_id=uuid.UUID(body.default_account_id) if body.default_account_id else None,
        frequency=body.frequency, notes=body.notes,
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return _src_out(s)


@sources_router.post("/{source_id}/archive", response_model=IncomeSourceOut)
def archive_src(workspace_id: uuid.UUID, source_id: uuid.UUID,
                user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    s = get_source(db, workspace_id, source_id)
    if s is None:
        raise api_error(404, "not_found", "Income source not found")
    s.status = "archived"
    db.commit()
    db.refresh(s)
    return _src_out(s)


@router.get("", response_model=list[IncomeOut])
def list_(workspace_id: uuid.UUID, status: str | None = None,
          user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    return [_out(i) for i in list_income(db, workspace_id, status)]


@router.post("", response_model=IncomeOut, status_code=201)
def create(workspace_id: uuid.UUID, body: IncomeCreateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    return _out(create_income(db, workspace_id, body.model_dump(), user.id))


@router.get("/{income_id}", response_model=IncomeOut)
def detail(workspace_id: uuid.UUID, income_id: uuid.UUID,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    i = get_income(db, workspace_id, income_id)
    if i is None:
        raise api_error(404, "not_found", "Income not found")
    return _out(i)


@router.patch("/{income_id}", response_model=IncomeOut)
def update(workspace_id: uuid.UUID, income_id: uuid.UUID, body: IncomeUpdateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    i = get_income(db, workspace_id, income_id)
    if i is None:
        raise api_error(404, "not_found", "Income not found")
    if i.status != "expected":
        raise api_error(409, "locked", "Only expected income can be edited")
    for f, v in body.model_dump(exclude_unset=True).items():
        setattr(i, f, v)
    db.commit()
    db.refresh(i)
    return _out(i)


@router.post("/{income_id}/receive", response_model=IncomeOut)
def receive(workspace_id: uuid.UUID, income_id: uuid.UUID, body: ReceiveIn,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    i = get_income(db, workspace_id, income_id)
    if i is None:
        raise api_error(404, "not_found", "Income not found")
    account = get_account(db, workspace_id, uuid.UUID(body.account_id))
    if account is None:
        raise api_error(400, "invalid_account", "Account not found in this workspace")
    return _out(receive_income(db, i, account, body.received_date, user.id))


@router.post("/{income_id}/cancel", response_model=IncomeOut)
def cancel(workspace_id: uuid.UUID, income_id: uuid.UUID,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    i = get_income(db, workspace_id, income_id)
    if i is None:
        raise api_error(404, "not_found", "Income not found")
    return _out(cancel_income(db, i, user.id))


@router.post("/{income_id}/reverse", response_model=IncomeOut)
def reverse(workspace_id: uuid.UUID, income_id: uuid.UUID,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    i = get_income(db, workspace_id, income_id)
    if i is None:
        raise api_error(404, "not_found", "Income not found")
    return _out(reverse_income(db, i, user.id))
