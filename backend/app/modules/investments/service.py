import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.audit.service import record_audit
from app.modules.investments.models import Investment
from app.modules.investments.repository import list_investments


def create_investment(db: Session, workspace_id: uuid.UUID, data: dict, actor_id: uuid.UUID) -> Investment:
    invested = Decimal(str(data["invested_amount"]))
    inv = Investment(
        workspace_id=workspace_id,
        member_id=data.get("member_id"),
        investment_name=data["investment_name"],
        institution=data.get("institution"),
        investment_type=data["investment_type"],
        reference_number=data.get("reference_number"),
        invested_amount=invested,
        current_value=invested,
        purchase_date=data["purchase_date"],
        maturity_date=data.get("maturity_date"),
        interest_rate=data.get("interest_rate"),
        status="active",
        notes=data.get("notes"),
    )
    db.add(inv)
    db.flush()
    record_audit(db, workspace_id, actor_id, "investment", inv.id, "create", {})
    db.commit()
    db.refresh(inv)
    return inv


def update_investment(db: Session, inv: Investment, data: dict, actor_id: uuid.UUID) -> Investment:
    if inv.status in ("redeemed", "closed"):
        raise api_error(409, "investment_closed", "Cannot edit a closed/redeemed investment")
    for field in ("investment_name", "institution", "reference_number", "current_value",
                  "maturity_date", "interest_rate", "notes"):
        if field in data and data[field] is not None:
            setattr(inv, field, data[field])
    db.flush()
    record_audit(db, inv.workspace_id, actor_id, "investment", inv.id, "update", {})
    db.commit()
    db.refresh(inv)
    return inv


def close_investment(db: Session, inv: Investment, actor_id: uuid.UUID) -> Investment:
    inv.status = "closed"
    db.flush()
    record_audit(db, inv.workspace_id, actor_id, "investment", inv.id, "close", {})
    db.commit()
    db.refresh(inv)
    return inv


def investments_summary(db: Session, workspace_id: uuid.UUID) -> dict:
    invs = list_investments(db, workspace_id)
    by_type: dict[str, dict] = {}
    total_invested = Decimal("0")
    total_current = Decimal("0")
    for inv in invs:
        if inv.status in ("redeemed", "closed"):
            continue
        t = inv.investment_type
        if t not in by_type:
            by_type[t] = {"investment_type": t, "count": 0, "total_invested": Decimal("0"), "total_current_value": Decimal("0")}
        by_type[t]["count"] += 1
        by_type[t]["total_invested"] += inv.invested_amount
        by_type[t]["total_current_value"] += inv.current_value
        total_invested += inv.invested_amount
        total_current += inv.current_value
    return {
        "by_type": list(by_type.values()),
        "total_invested": total_invested,
        "total_current_value": total_current,
    }


def fd_projected_maturity(inv: Investment) -> Decimal | None:
    if inv.investment_type != "fd" or not inv.interest_rate:
        return None
    days = (date.today() - inv.purchase_date).days
    if days <= 0:
        return inv.invested_amount
    accrued = inv.invested_amount * inv.interest_rate / 100 * Decimal(str(days)) / 365
    return (inv.invested_amount + accrued).quantize(Decimal("0.01"))
