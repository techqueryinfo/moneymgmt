import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, field_validator


class LoanCreateIn(BaseModel):
    lender: str
    loan_name: str
    loan_type: str
    reference_number: Optional[str] = None
    original_principal: Decimal
    disbursed_amount: Optional[Decimal] = None
    current_rate: Decimal
    rate_type: str
    tenure_months: int
    start_date: date
    first_emi_date: Optional[date] = None
    emi_due_day: Optional[int] = None
    emi_amount: Optional[Decimal] = None
    processing_fee: Optional[Decimal] = None
    member_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None

    @field_validator("original_principal")
    @classmethod
    def principal_positive(cls, v):
        if v <= 0:
            raise ValueError("original_principal must be positive")
        return v

    @field_validator("current_rate")
    @classmethod
    def rate_positive(cls, v):
        if v <= 0:
            raise ValueError("current_rate must be positive")
        return v

    @field_validator("tenure_months")
    @classmethod
    def tenure_positive(cls, v):
        if v <= 0:
            raise ValueError("tenure_months must be positive")
        return v


class LoanUpdateIn(BaseModel):
    lender: Optional[str] = None
    loan_name: Optional[str] = None
    reference_number: Optional[str] = None
    rate_type: Optional[str] = None
    emi_due_day: Optional[int] = None
    processing_fee: Optional[Decimal] = None
    member_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None


class LoanOut(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    member_id: Optional[uuid.UUID]
    lender: str
    loan_name: str
    loan_type: str
    reference_number: Optional[str]
    original_principal: Decimal
    disbursed_amount: Optional[Decimal]
    current_rate: Decimal
    rate_type: str
    tenure_months: int
    start_date: date
    first_emi_date: Optional[date]
    emi_due_day: Optional[int]
    emi_amount: Optional[Decimal]
    processing_fee: Optional[Decimal]
    outstanding_principal: Decimal
    status: str
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LoanPaymentCreateIn(BaseModel):
    payment_date: date
    total_amount: Decimal
    principal_amount: Decimal
    interest_amount: Decimal
    account_id: uuid.UUID
    notes: Optional[str] = None


class LoanPaymentOut(BaseModel):
    id: uuid.UUID
    loan_id: uuid.UUID
    account_id: uuid.UUID
    payment_date: date
    total_amount: Decimal
    principal_amount: Decimal
    interest_amount: Decimal
    status: str
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class LoanPrepaymentCreateIn(BaseModel):
    payment_date: date
    amount: Decimal
    account_id: uuid.UUID
    notes: Optional[str] = None


class LoanPrepaymentOut(BaseModel):
    id: uuid.UUID
    loan_id: uuid.UUID
    account_id: uuid.UUID
    payment_date: date
    amount: Decimal
    status: str
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class LoanRateChangeCreateIn(BaseModel):
    old_rate: Decimal
    new_rate: Decimal
    effective_date: date
    notes: Optional[str] = None


class LoanRateChangeOut(BaseModel):
    id: uuid.UUID
    loan_id: uuid.UUID
    old_rate: Decimal
    new_rate: Decimal
    effective_date: date
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class LoanBalanceOverrideCreateIn(BaseModel):
    effective_date: date
    balance: Decimal
    source: Optional[str] = None
    notes: Optional[str] = None


class LoanBalanceOverrideOut(BaseModel):
    id: uuid.UUID
    loan_id: uuid.UUID
    effective_date: date
    balance: Decimal
    source: Optional[str]
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class LoanScheduleOut(BaseModel):
    segments: list
    is_estimate: bool
    warning: str
