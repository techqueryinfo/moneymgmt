import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, field_validator


class InvestmentCreateIn(BaseModel):
    investment_name: str
    investment_type: str
    invested_amount: Decimal
    purchase_date: date
    institution: Optional[str] = None
    reference_number: Optional[str] = None
    maturity_date: Optional[date] = None
    interest_rate: Optional[Decimal] = None
    member_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None

    @field_validator("invested_amount")
    @classmethod
    def positive(cls, v):
        if v <= 0:
            raise ValueError("invested_amount must be positive")
        return v


class InvestmentUpdateIn(BaseModel):
    investment_name: Optional[str] = None
    institution: Optional[str] = None
    reference_number: Optional[str] = None
    current_value: Optional[Decimal] = None
    maturity_date: Optional[date] = None
    interest_rate: Optional[Decimal] = None
    notes: Optional[str] = None


class InvestmentOut(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    member_id: Optional[uuid.UUID]
    investment_name: str
    institution: Optional[str]
    investment_type: str
    reference_number: Optional[str]
    invested_amount: Decimal
    current_value: Decimal
    purchase_date: date
    maturity_date: Optional[date]
    interest_rate: Optional[Decimal]
    status: str
    notes: Optional[str]
    projected_maturity: Optional[Decimal] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class InvestmentSummaryOut(BaseModel):
    by_type: list
    total_invested: Decimal
    total_current_value: Decimal
