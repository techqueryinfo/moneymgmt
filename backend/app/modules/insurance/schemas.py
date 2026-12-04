import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, field_validator


class PolicyCreateIn(BaseModel):
    provider: str
    policy_name: str
    policy_type: str
    reference_number: Optional[str] = None
    sum_assured: Optional[Decimal] = None
    coverage_amount: Optional[Decimal] = None
    premium_amount: Decimal
    premium_frequency: str
    premium_due_date: Optional[int] = None
    start_date: date
    end_date: Optional[date] = None
    nominee_name: Optional[str] = None
    nominee_relationship: Optional[str] = None
    payment_account_id: Optional[uuid.UUID] = None
    member_id: Optional[uuid.UUID] = None
    insured_member_ids: Optional[list[str]] = None
    notes: Optional[str] = None

    @field_validator("premium_amount")
    @classmethod
    def premium_positive(cls, v):
        if v <= 0:
            raise ValueError("premium_amount must be positive")
        return v


class PolicyUpdateIn(BaseModel):
    provider: Optional[str] = None
    policy_name: Optional[str] = None
    reference_number: Optional[str] = None
    end_date: Optional[date] = None
    nominee_name: Optional[str] = None
    nominee_relationship: Optional[str] = None
    payment_account_id: Optional[uuid.UUID] = None
    premium_due_date: Optional[int] = None
    insured_member_ids: Optional[list[str]] = None
    notes: Optional[str] = None


class PolicyOut(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    member_id: Optional[uuid.UUID]
    insured_member_ids: Optional[list] = None
    provider: str
    policy_name: str
    policy_type: str
    reference_number: Optional[str]
    sum_assured: Optional[Decimal]
    coverage_amount: Optional[Decimal]
    premium_amount: Decimal
    premium_frequency: str
    premium_due_date: Optional[int]
    start_date: date
    end_date: Optional[date]
    nominee_name: Optional[str]
    nominee_relationship: Optional[str]
    payment_account_id: Optional[uuid.UUID]
    status: str
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PolicyPaymentCreateIn(BaseModel):
    payment_date: date
    amount: Decimal
    period_from: Optional[date] = None
    period_to: Optional[date] = None
    account_id: uuid.UUID
    notes: Optional[str] = None


class PolicyPaymentOut(BaseModel):
    id: uuid.UUID
    policy_id: uuid.UUID
    account_id: uuid.UUID
    payment_date: date
    amount: Decimal
    period_from: Optional[date]
    period_to: Optional[date]
    status: str
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class CoverageSummaryOut(BaseModel):
    by_type: list
    total_annual_premium: Decimal
    active_count: int
