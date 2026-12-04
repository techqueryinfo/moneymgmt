from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class AllocationIn(BaseModel):
    member_id: str
    amount: Decimal = Field(gt=0)


class AllocationOut(BaseModel):
    member_id: str
    amount: Decimal


class ExpenseCreateIn(BaseModel):
    category_id: str
    amount: Decimal = Field(gt=0)
    expense_date: date
    paid_by_member_id: str | None = None
    beneficiary_member_id: str | None = None
    account_id: str | None = None
    merchant: str | None = Field(default=None, max_length=255)
    description: str | None = None
    is_shared: bool = False
    is_recurring: bool = False
    status: str = Field(default="planned", pattern="^(planned|paid)$")
    notes: str | None = None
    allocations: list[AllocationIn] = Field(default_factory=list)


class ExpenseUpdateIn(BaseModel):
    category_id: str | None = None
    amount: Decimal | None = Field(default=None, gt=0)
    expense_date: date | None = None
    merchant: str | None = Field(default=None, max_length=255)
    description: str | None = None
    is_shared: bool | None = None
    notes: str | None = None


class PayIn(BaseModel):
    account_id: str


class ExpenseOut(BaseModel):
    id: str
    category_id: str
    amount: Decimal
    expense_date: date
    paid_by_member_id: str | None
    beneficiary_member_id: str | None
    account_id: str | None
    merchant: str | None
    description: str | None
    is_shared: bool
    status: str
    notes: str | None
    allocations: list[AllocationOut]


class CategoryTotalOut(BaseModel):
    category_id: str
    total: Decimal
