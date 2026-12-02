import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.accounts.repository import get_account
from app.modules.accounts.service import apply_balance_delta
from app.modules.audit.service import record_audit
from app.modules.transfers.models import Transfer


def create_transfer(db: Session, workspace_id: uuid.UUID, data: dict, actor_id) -> Transfer:
    from_id = uuid.UUID(data["from_account_id"])
    to_id = uuid.UUID(data["to_account_id"])
    if from_id == to_id:
        raise api_error(400, "same_account", "Cannot transfer to the same account")

    from_acc = get_account(db, workspace_id, from_id)
    to_acc = get_account(db, workspace_id, to_id)
    if from_acc is None or to_acc is None:
        raise api_error(400, "invalid_account", "Both accounts must exist in this workspace")
    if from_acc.status != "active" or to_acc.status != "active":
        raise api_error(400, "inactive_account", "Both accounts must be active")

    transfer = Transfer(
        workspace_id=workspace_id,
        from_account_id=from_id,
        to_account_id=to_id,
        amount=data["amount"],
        transfer_date=data["transfer_date"],
        description=data.get("description"),
        status="completed",
    )
    db.add(transfer)
    db.flush()

    apply_balance_delta(db, from_acc, -transfer.amount, transfer.transfer_date, "transfer",
                        note="Transfer out", ref_type="transfer", ref_id=transfer.id)
    apply_balance_delta(db, to_acc, transfer.amount, transfer.transfer_date, "transfer",
                        note="Transfer in", ref_type="transfer", ref_id=transfer.id)
    record_audit(db, workspace_id, actor_id, "transfer", transfer.id, "posted",
                 {"amount": {"old": None, "new": str(transfer.amount)}})
    db.commit()
    db.refresh(transfer)
    return transfer


def reverse_transfer(db: Session, transfer: Transfer, actor_id) -> Transfer:
    if transfer.status != "completed":
        raise api_error(409, "cannot_reverse", "Only completed transfers can be reversed")
    from_acc = get_account(db, transfer.workspace_id, transfer.from_account_id)
    to_acc = get_account(db, transfer.workspace_id, transfer.to_account_id)
    apply_balance_delta(db, from_acc, transfer.amount, transfer.transfer_date, "reversal",
                        note="Transfer reversal in", ref_type="transfer", ref_id=transfer.id)
    apply_balance_delta(db, to_acc, -transfer.amount, transfer.transfer_date, "reversal",
                        note="Transfer reversal out", ref_type="transfer", ref_id=transfer.id)
    transfer.status = "reversed"
    transfer.reversed_at = datetime.now(timezone.utc)
    record_audit(db, transfer.workspace_id, actor_id, "transfer", transfer.id, "reversed",
                 {"status": {"old": "completed", "new": "reversed"}})
    db.commit()
    db.refresh(transfer)
    return transfer
