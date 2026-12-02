from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

_TYPE = "^(salary|bonus|business|freelance|rental|interest|other)$"
_FREQ = "^(one_time|weekly|monthly|yearly)$"


class IncomeSourceCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    income_type: str = Field(pattern=_TYPE)
    received_by_member_id: str | None = None
    default_account_id: str | None = None
    frequency: str = Field(default="monthly", pattern=_FREQ)
    notes: str | None = None


class IncomeSourceOut(BaseModel):
    id: str
    name: str
    income_type: str
    received_by_member_id: str | None
    default_account_id: str | None
    frequency: str
    status: str


class IncomeCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    income_type: str = Field(pattern=_TYPE)
    amount: Decimal = Field(gt=0)
    currency: str = "INR"
    received_by_member_id: str | None = None
    source_id: str | None = None
    expected_date: date | None = None
    received_date: date | None = None
    account_id: str | None = None
    status: str = Field(default="expected", pattern="^(expected|received)$")
    notes: str | None = None


class IncomeUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    amount: Decimal | None = Field(default=None, gt=0)
    expected_date: date | None = None
    notes: str | None = None


class ReceiveIn(BaseModel):
    account_id: str
    received_date: date


class IncomeOut(BaseModel):
    id: str
    name: str
    income_type: str
    amount: Decimal
    currency: str
    received_by_member_id: str | None
    account_id: str | None
    expected_date: date | None
    received_date: date | None
    status: str
    notes: str | None
