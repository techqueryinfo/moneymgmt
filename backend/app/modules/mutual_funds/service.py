import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.accounts.service import apply_balance_delta
from app.modules.audit.service import record_audit
from app.modules.mutual_funds.models import MFNavHistory, MFTransaction, MutualFundFolio, SIP
from app.modules.mutual_funds.repository import latest_nav, list_transactions

_DEBIT_TYPES = {"purchase", "switch_in"}
_CREDIT_TYPES = {"redemption", "switch_out", "dividend_payout"}
_UNIT_IN_TYPES = {"purchase", "switch_in", "dividend_reinvest"}
_UNIT_OUT_TYPES = {"redemption", "switch_out"}


def folio_current_value(db: Session, folio_id: uuid.UUID) -> Decimal | None:
    nav_row = latest_nav(db, folio_id)
    if not nav_row:
        return None
    txns = list_transactions(db, folio_id)
    units = Decimal("0")
    for t in txns:
        if t.status != "recorded":
            continue
        if t.transaction_type in _UNIT_IN_TYPES:
            units += t.units
        elif t.transaction_type in _UNIT_OUT_TYPES:
            units -= t.units
    return (units * nav_row.nav).quantize(Decimal("0.01"))


def folio_current_units(db: Session, folio_id: uuid.UUID) -> Decimal:
    txns = list_transactions(db, folio_id)
    units = Decimal("0")
    for t in txns:
        if t.status != "recorded":
            continue
        if t.transaction_type in _UNIT_IN_TYPES:
            units += t.units
        elif t.transaction_type in _UNIT_OUT_TYPES:
            units -= t.units
    return units


def create_folio(db: Session, workspace_id: uuid.UUID, data: dict, actor_id: uuid.UUID) -> MutualFundFolio:
    folio = MutualFundFolio(
        workspace_id=workspace_id,
        member_id=data.get("member_id"),
        fund_name=data["fund_name"],
        amfi_code=data.get("amfi_code"),
        folio_number=data.get("folio_number"),
        fund_type=data["fund_type"],
        status="active",
        notes=data.get("notes"),
    )
    db.add(folio)
    db.flush()
    record_audit(db, workspace_id, actor_id, "mf_folio", folio.id, "create", {})
    db.commit()
    db.refresh(folio)
    return folio


def update_folio(db: Session, folio: MutualFundFolio, data: dict, actor_id: uuid.UUID) -> MutualFundFolio:
    for field in ("fund_name", "amfi_code", "folio_number", "notes"):
        if field in data and data[field] is not None:
            setattr(folio, field, data[field])
    db.flush()
    record_audit(db, folio.workspace_id, actor_id, "mf_folio", folio.id, "update", {})
    db.commit()
    db.refresh(folio)
    return folio


def close_folio(db: Session, folio: MutualFundFolio, actor_id: uuid.UUID) -> MutualFundFolio:
    folio.status = "closed"
    db.flush()
    record_audit(db, folio.workspace_id, actor_id, "mf_folio", folio.id, "close", {})
    db.commit()
    db.refresh(folio)
    return folio


def record_transaction(
    db: Session, folio: MutualFundFolio, account, data: dict, actor_id: uuid.UUID
) -> MFTransaction:
    txn_type = data["transaction_type"]
    units = Decimal(str(data["units"]))
    if txn_type in _UNIT_OUT_TYPES:
        held = folio_current_units(db, folio.id)
        if units > held:
            raise api_error(422, "insufficient_units", f"Cannot redeem {units} units; only {held} held")

    txn = MFTransaction(
        folio_id=folio.id,
        workspace_id=folio.workspace_id,
        account_id=account.id if account else None,
        transaction_date=data["transaction_date"],
        transaction_type=txn_type,
        units=units,
        nav=Decimal(str(data["nav"])),
        amount=Decimal(str(data["amount"])),
        status="recorded",
        notes=data.get("notes"),
    )
    db.add(txn)
    db.flush()

    if txn_type in _DEBIT_TYPES and account:
        apply_balance_delta(
            db, account, -txn.amount, txn.transaction_date,
            "mf_purchase", note=f"MF: {folio.fund_name}",
            ref_type="mf_transaction", ref_id=txn.id,
        )
    elif txn_type in _CREDIT_TYPES and account:
        apply_balance_delta(
            db, account, txn.amount, txn.transaction_date,
            "mf_redeem", note=f"MF: {folio.fund_name}",
            ref_type="mf_transaction", ref_id=txn.id,
        )

    record_audit(db, folio.workspace_id, actor_id, "mf_folio", folio.id, "buy" if txn_type in _DEBIT_TYPES else "sell", {})
    db.commit()
    db.refresh(txn)
    return txn


def reverse_transaction(
    db: Session, folio: MutualFundFolio, txn: MFTransaction, account, actor_id: uuid.UUID
) -> MFTransaction:
    if txn.status == "reversed":
        raise api_error(409, "already_reversed", "Transaction already reversed")
    txn.status = "reversed"
    db.flush()

    txn_type = txn.transaction_type
    if txn_type in _DEBIT_TYPES and account:
        apply_balance_delta(
            db, account, txn.amount, txn.transaction_date,
            "mf_purchase", note=f"MF reversal: {folio.fund_name}",
            ref_type="mf_transaction", ref_id=txn.id,
        )
    elif txn_type in _CREDIT_TYPES and account:
        apply_balance_delta(
            db, account, -txn.amount, txn.transaction_date,
            "mf_redeem", note=f"MF reversal: {folio.fund_name}",
            ref_type="mf_transaction", ref_id=txn.id,
        )

    record_audit(db, folio.workspace_id, actor_id, "mf_folio", folio.id, "buy_rev" if txn_type in _DEBIT_TYPES else "sell_rev", {})
    db.commit()
    db.refresh(txn)
    return txn


def add_nav(db: Session, folio: MutualFundFolio, data: dict, actor_id: uuid.UUID) -> MFNavHistory:
    existing = db.query(MFNavHistory).filter_by(folio_id=folio.id, nav_date=data["nav_date"]).first()
    if existing:
        existing.nav = Decimal(str(data["nav"]))
        db.flush()
        db.commit()
        db.refresh(existing)
        return existing
    nav_row = MFNavHistory(
        folio_id=folio.id,
        workspace_id=folio.workspace_id,
        nav_date=data["nav_date"],
        nav=Decimal(str(data["nav"])),
    )
    db.add(nav_row)
    db.flush()
    record_audit(db, folio.workspace_id, actor_id, "mf_folio", folio.id, "nav", {})
    db.commit()
    db.refresh(nav_row)
    return nav_row


def create_sip(db: Session, folio: MutualFundFolio, data: dict, actor_id: uuid.UUID) -> SIP:
    sip = SIP(
        folio_id=folio.id,
        workspace_id=folio.workspace_id,
        account_id=data.get("account_id"),
        amount=Decimal(str(data["amount"])),
        frequency=data["frequency"],
        start_date=data["start_date"],
        end_date=data.get("end_date"),
        sip_date=data.get("sip_date"),
        status="active",
        notes=data.get("notes"),
    )
    db.add(sip)
    db.flush()
    record_audit(db, folio.workspace_id, actor_id, "mf_folio", folio.id, "create", {})
    db.commit()
    db.refresh(sip)
    return sip


def update_sip(db: Session, sip: SIP, data: dict, actor_id: uuid.UUID) -> SIP:
    for field in ("amount", "frequency", "end_date", "sip_date", "status", "notes", "account_id"):
        if field in data and data[field] is not None:
            setattr(sip, field, data[field])
    db.flush()
    record_audit(db, sip.workspace_id, actor_id, "mf_folio", sip.folio_id, "sip_update", {})
    db.commit()
    db.refresh(sip)
    return sip
