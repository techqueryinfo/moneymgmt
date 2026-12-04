import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, field_validator


class FolioCreateIn(BaseModel):
    fund_name: str
    fund_type: str
    amfi_code: Optional[str] = None
    folio_number: Optional[str] = None
    member_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None


class FolioUpdateIn(BaseModel):
    fund_name: Optional[str] = None
    amfi_code: Optional[str] = None
    folio_number: Optional[str] = None
    notes: Optional[str] = None


class FolioOut(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    member_id: Optional[uuid.UUID]
    fund_name: str
    amfi_code: Optional[str]
    folio_number: Optional[str]
    fund_type: str
    status: str
    notes: Optional[str]
    current_units: Optional[Decimal] = None
    current_value: Optional[Decimal] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MFTransactionCreateIn(BaseModel):
    transaction_date: date
    transaction_type: str
    units: Decimal
    nav: Decimal
    amount: Decimal
    account_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None

    @field_validator("units", "nav", "amount")
    @classmethod
    def positive(cls, v):
        if v <= 0:
            raise ValueError("Must be positive")
        return v


class MFTransactionOut(BaseModel):
    id: uuid.UUID
    folio_id: uuid.UUID
    account_id: Optional[uuid.UUID]
    transaction_date: date
    transaction_type: str
    units: Decimal
    nav: Decimal
    amount: Decimal
    status: str
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class NavCreateIn(BaseModel):
    nav_date: date
    nav: Decimal

    @field_validator("nav")
    @classmethod
    def positive(cls, v):
        if v <= 0:
            raise ValueError("NAV must be positive")
        return v


class NavOut(BaseModel):
    id: uuid.UUID
    folio_id: uuid.UUID
    nav_date: date
    nav: Decimal
    created_at: datetime

    model_config = {"from_attributes": True}


class SIPCreateIn(BaseModel):
    amount: Decimal
    frequency: str
    start_date: date
    end_date: Optional[date] = None
    sip_date: Optional[int] = None
    account_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None

    @field_validator("amount")
    @classmethod
    def positive(cls, v):
        if v <= 0:
            raise ValueError("Amount must be positive")
        return v


class SIPUpdateIn(BaseModel):
    amount: Optional[Decimal] = None
    frequency: Optional[str] = None
    end_date: Optional[date] = None
    sip_date: Optional[int] = None
    status: Optional[str] = None
    account_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None


class SIPOut(BaseModel):
    id: uuid.UUID
    folio_id: uuid.UUID
    account_id: Optional[uuid.UUID]
    amount: Decimal
    frequency: str
    start_date: date
    end_date: Optional[date]
    sip_date: Optional[int]
    status: str
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
