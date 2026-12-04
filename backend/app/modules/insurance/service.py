import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.accounts.service import apply_balance_delta
from app.modules.audit.service import record_audit
from app.modules.insurance.models import InsurancePolicy, PolicyPayment
from app.modules.insurance.repository import list_policies


_FREQUENCY_MULTIPLIER = {
    "monthly": Decimal("12"),
    "quarterly": Decimal("4"),
    "half_yearly": Decimal("2"),
    "yearly": Decimal("1"),
}


def create_policy(db: Session, workspace_id: uuid.UUID, data: dict, actor_id: uuid.UUID) -> InsurancePolicy:
    policy = InsurancePolicy(
        workspace_id=workspace_id,
        member_id=data.get("member_id"),
        insured_member_ids=data.get("insured_member_ids") or [],
        provider=data["provider"],
        policy_name=data["policy_name"],
        policy_type=data["policy_type"],
        reference_number=data.get("reference_number"),
        sum_assured=data.get("sum_assured"),
        coverage_amount=data.get("coverage_amount"),
        premium_amount=Decimal(str(data["premium_amount"])),
        premium_frequency=data["premium_frequency"],
        premium_due_date=data.get("premium_due_date"),
        start_date=data["start_date"],
        end_date=data.get("end_date"),
        nominee_name=data.get("nominee_name"),
        nominee_relationship=data.get("nominee_relationship"),
        payment_account_id=data.get("payment_account_id"),
        status="active",
        notes=data.get("notes"),
    )
    db.add(policy)
    db.flush()
    record_audit(db, workspace_id, actor_id, "insurance", policy.id, "create", {})
    db.commit()
    db.refresh(policy)
    return policy


def update_policy(db: Session, policy: InsurancePolicy, data: dict, actor_id: uuid.UUID) -> InsurancePolicy:
    for field in ("provider", "policy_name", "reference_number", "nominee_name",
                  "nominee_relationship", "end_date", "notes", "payment_account_id",
                  "insured_member_ids", "premium_due_date"):
        if field in data and data[field] is not None:
            setattr(policy, field, data[field])
    db.flush()
    record_audit(db, policy.workspace_id, actor_id, "insurance", policy.id, "update", {})
    db.commit()
    db.refresh(policy)
    return policy


def archive_policy(db: Session, policy: InsurancePolicy, actor_id: uuid.UUID) -> InsurancePolicy:
    policy.status = "archived"
    db.flush()
    record_audit(db, policy.workspace_id, actor_id, "insurance", policy.id, "archive", {})
    db.commit()
    db.refresh(policy)
    return policy


def record_premium(
    db: Session, policy: InsurancePolicy, account, data: dict, actor_id: uuid.UUID
) -> PolicyPayment:
    payment = PolicyPayment(
        policy_id=policy.id,
        workspace_id=policy.workspace_id,
        account_id=account.id,
        payment_date=data["payment_date"],
        amount=Decimal(str(data["amount"])),
        period_from=data.get("period_from"),
        period_to=data.get("period_to"),
        status="recorded",
        notes=data.get("notes"),
    )
    db.add(payment)
    db.flush()
    apply_balance_delta(
        db, account, -payment.amount, payment.payment_date,
        "ins_premium", note=f"Premium: {policy.policy_name}",
        ref_type="policy_payment", ref_id=payment.id,
    )
    record_audit(db, policy.workspace_id, actor_id, "insurance", policy.id, "pay", {})
    db.commit()
    db.refresh(payment)
    return payment


def reverse_premium(
    db: Session, policy: InsurancePolicy, payment: PolicyPayment, account, actor_id: uuid.UUID
) -> PolicyPayment:
    if payment.status == "reversed":
        raise api_error(409, "already_reversed", "Payment already reversed")
    payment.status = "reversed"
    db.flush()
    apply_balance_delta(
        db, account, payment.amount, payment.payment_date,
        "ins_prem_rev", note=f"Premium reversal: {policy.policy_name}",
        ref_type="policy_payment", ref_id=payment.id,
    )
    record_audit(db, policy.workspace_id, actor_id, "insurance", policy.id, "pay_reverse", {})
    db.commit()
    db.refresh(payment)
    return payment


def coverage_summary(db: Session, workspace_id: uuid.UUID) -> dict:
    policies = list_policies(db, workspace_id, status="active")
    by_type: dict[str, dict] = {}
    total_annual = Decimal("0")

    for p in policies:
        pt = p.policy_type
        if pt not in by_type:
            by_type[pt] = {"policy_type": pt, "count": 0, "total_sum_assured": Decimal("0"), "annual_premium": Decimal("0")}
        by_type[pt]["count"] += 1
        by_type[pt]["total_sum_assured"] += p.sum_assured or Decimal("0")
        multiplier = _FREQUENCY_MULTIPLIER.get(p.premium_frequency, Decimal("1"))
        annual = p.premium_amount * multiplier
        by_type[pt]["annual_premium"] += annual
        total_annual += annual

    return {
        "by_type": list(by_type.values()),
        "total_annual_premium": total_annual,
        "active_count": len(policies),
    }
