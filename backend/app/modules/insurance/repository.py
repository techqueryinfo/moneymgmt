import uuid

from sqlalchemy.orm import Session

from app.modules.insurance.models import InsurancePolicy, PolicyPayment


def get_policy(db: Session, policy_id: uuid.UUID, workspace_id: uuid.UUID) -> InsurancePolicy | None:
    return db.query(InsurancePolicy).filter_by(id=policy_id, workspace_id=workspace_id).first()


def list_policies(db: Session, workspace_id: uuid.UUID, status: str | None = None) -> list[InsurancePolicy]:
    q = db.query(InsurancePolicy).filter_by(workspace_id=workspace_id)
    if status:
        q = q.filter(InsurancePolicy.status == status)
    return q.order_by(InsurancePolicy.created_at.desc()).all()


def list_policy_payments(db: Session, policy_id: uuid.UUID) -> list[PolicyPayment]:
    return db.query(PolicyPayment).filter_by(policy_id=policy_id).order_by(PolicyPayment.payment_date.desc()).all()


def get_policy_payment(db: Session, payment_id: uuid.UUID, policy_id: uuid.UUID) -> PolicyPayment | None:
    return db.query(PolicyPayment).filter_by(id=payment_id, policy_id=policy_id).first()
