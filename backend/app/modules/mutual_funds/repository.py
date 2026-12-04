import uuid

from sqlalchemy.orm import Session

from app.modules.mutual_funds.models import MFNavHistory, MFTransaction, MutualFundFolio, SIP


def get_folio(db: Session, folio_id: uuid.UUID, workspace_id: uuid.UUID) -> MutualFundFolio | None:
    return db.query(MutualFundFolio).filter_by(id=folio_id, workspace_id=workspace_id).first()


def list_folios(db: Session, workspace_id: uuid.UUID, status: str | None = None, member_id: uuid.UUID | None = None) -> list[MutualFundFolio]:
    q = db.query(MutualFundFolio).filter_by(workspace_id=workspace_id)
    if status:
        q = q.filter(MutualFundFolio.status == status)
    if member_id:
        q = q.filter(MutualFundFolio.member_id == member_id)
    return q.order_by(MutualFundFolio.created_at.desc()).all()


def get_transaction(db: Session, txn_id: uuid.UUID, folio_id: uuid.UUID) -> MFTransaction | None:
    return db.query(MFTransaction).filter_by(id=txn_id, folio_id=folio_id).first()


def list_transactions(db: Session, folio_id: uuid.UUID) -> list[MFTransaction]:
    return db.query(MFTransaction).filter_by(folio_id=folio_id).order_by(MFTransaction.transaction_date.desc()).all()


def get_nav(db: Session, nav_id: uuid.UUID, folio_id: uuid.UUID) -> MFNavHistory | None:
    return db.query(MFNavHistory).filter_by(id=nav_id, folio_id=folio_id).first()


def list_nav_history(db: Session, folio_id: uuid.UUID) -> list[MFNavHistory]:
    return db.query(MFNavHistory).filter_by(folio_id=folio_id).order_by(MFNavHistory.nav_date.desc()).all()


def latest_nav(db: Session, folio_id: uuid.UUID) -> MFNavHistory | None:
    return db.query(MFNavHistory).filter_by(folio_id=folio_id).order_by(MFNavHistory.nav_date.desc()).first()


def get_sip(db: Session, sip_id: uuid.UUID, folio_id: uuid.UUID) -> SIP | None:
    return db.query(SIP).filter_by(id=sip_id, folio_id=folio_id).first()


def list_sips(db: Session, folio_id: uuid.UUID) -> list[SIP]:
    return db.query(SIP).filter_by(folio_id=folio_id).order_by(SIP.created_at.desc()).all()
