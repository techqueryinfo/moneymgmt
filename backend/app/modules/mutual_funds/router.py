import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.accounts.repository import get_account
from app.modules.auth.dependencies import get_current_user
from app.modules.mutual_funds.repository import (
    get_folio, get_nav, get_sip, get_transaction,
    list_folios, list_nav_history, list_sips, list_transactions,
)
from app.modules.mutual_funds.schemas import (
    FolioCreateIn, FolioOut, FolioUpdateIn,
    MFTransactionCreateIn, MFTransactionOut,
    NavCreateIn, NavOut,
    SIPCreateIn, SIPOut, SIPUpdateIn,
)
from app.modules.mutual_funds.service import (
    add_nav, close_folio, create_folio, create_sip,
    folio_current_units, folio_current_value,
    record_transaction, reverse_transaction, update_folio, update_sip,
)

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/mutual-funds", tags=["mutual-funds"])


def _folio_or_404(db, folio_id, workspace_id):
    folio = get_folio(db, folio_id, workspace_id)
    if not folio:
        raise api_error(404, "folio_not_found", "Folio not found")
    return folio


def _folio_out(db, folio):
    data = FolioOut.model_validate(folio).model_dump()
    data["current_units"] = folio_current_units(db, folio.id)
    data["current_value"] = folio_current_value(db, folio.id)
    return data


@router.get("", response_model=list[FolioOut])
def list_folios_route(
    workspace_id: uuid.UUID,
    status: str | None = None,
    member_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    folios = list_folios(db, workspace_id, status=status, member_id=member_id)
    return [_folio_out(db, f) for f in folios]


@router.post("", response_model=FolioOut, status_code=201)
def create_folio_route(
    workspace_id: uuid.UUID,
    body: FolioCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    folio = create_folio(db, workspace_id, body.model_dump(), user.id)
    return _folio_out(db, folio)


@router.get("/{folio_id}", response_model=FolioOut)
def get_folio_route(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    folio = _folio_or_404(db, folio_id, workspace_id)
    return _folio_out(db, folio)


@router.patch("/{folio_id}", response_model=FolioOut)
def update_folio_route(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    body: FolioUpdateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    folio = _folio_or_404(db, folio_id, workspace_id)
    folio = update_folio(db, folio, body.model_dump(exclude_unset=True), user.id)
    return _folio_out(db, folio)


@router.post("/{folio_id}/close", response_model=FolioOut)
def close_folio_route(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    folio = _folio_or_404(db, folio_id, workspace_id)
    folio = close_folio(db, folio, user.id)
    return _folio_out(db, folio)


@router.post("/{folio_id}/transactions", response_model=MFTransactionOut, status_code=201)
def record_transaction_route(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    body: MFTransactionCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    folio = _folio_or_404(db, folio_id, workspace_id)
    account = None
    if body.account_id:
        account = get_account(db, workspace_id, body.account_id)
        if not account:
            raise api_error(404, "account_not_found", "Account not found")
    return record_transaction(db, folio, account, body.model_dump(), user.id)


@router.get("/{folio_id}/transactions", response_model=list[MFTransactionOut])
def list_transactions_route(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    folio = _folio_or_404(db, folio_id, workspace_id)
    return list_transactions(db, folio.id)


@router.post("/{folio_id}/transactions/{txn_id}/reverse", response_model=MFTransactionOut)
def reverse_transaction_route(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    txn_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    folio = _folio_or_404(db, folio_id, workspace_id)
    txn = get_transaction(db, txn_id, folio.id)
    if not txn:
        raise api_error(404, "transaction_not_found", "Transaction not found")
    account = get_account(db, workspace_id, txn.account_id) if txn.account_id else None
    return reverse_transaction(db, folio, txn, account, user.id)


@router.post("/{folio_id}/nav", response_model=NavOut, status_code=201)
def add_nav_route(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    body: NavCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    folio = _folio_or_404(db, folio_id, workspace_id)
    return add_nav(db, folio, body.model_dump(), user.id)


@router.get("/{folio_id}/nav", response_model=list[NavOut])
def list_nav_route(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    folio = _folio_or_404(db, folio_id, workspace_id)
    return list_nav_history(db, folio.id)


@router.get("/{folio_id}/sips", response_model=list[SIPOut])
def list_sips_route(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")
    folio = _folio_or_404(db, folio_id, workspace_id)
    return list_sips(db, folio.id)


@router.post("/{folio_id}/sips", response_model=SIPOut, status_code=201)
def create_sip_route(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    body: SIPCreateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    folio = _folio_or_404(db, folio_id, workspace_id)
    return create_sip(db, folio, body.model_dump(), user.id)


@router.patch("/{folio_id}/sips/{sip_id}", response_model=SIPOut)
def update_sip_route(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    sip_id: uuid.UUID,
    body: SIPUpdateIn,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    folio = _folio_or_404(db, folio_id, workspace_id)
    sip = get_sip(db, sip_id, folio.id)
    if not sip:
        raise api_error(404, "sip_not_found", "SIP not found")
    return update_sip(db, sip, body.model_dump(exclude_unset=True), user.id)
