from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

_TYPE = "^(savings|salary|current|cash_wallet|fd_reference|credit_card|other)$"


class AccountCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    account_type: str = Field(pattern=_TYPE)
    institution: str | None = None
    owner_member_id: str | None = None
    currency: str = "INR"
    opening_balance: Decimal = Decimal("0.00")
    masked_identifier: str | None = Field(default=None, max_length=64)
    is_shared: bool = False
    notes: str | None = None


class AccountUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    institution: str | None = None
    owner_member_id: str | None = None
    masked_identifier: str | None = Field(default=None, max_length=64)
    is_shared: bool | None = None
    notes: str | None = None


class BalanceUpdateIn(BaseModel):
    balance: Decimal
    effective_date: date
    note: str | None = None


class AccountOut(BaseModel):
    id: str
    name: str
    account_type: str
    institution: str | None
    owner_member_id: str | None
    currency: str
    opening_balance: Decimal
    current_balance: Decimal
    masked_identifier: str | None
    is_shared: bool
    status: str
    notes: str | None


class SnapshotOut(BaseModel):
    id: str
    balance: Decimal
    effective_date: date
    source: str
    note: str | None
