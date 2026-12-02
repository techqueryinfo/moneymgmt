from decimal import Decimal

from pydantic import BaseModel


class SafeToSpendOut(BaseModel):
    available_cash: Decimal
    upcoming_income: Decimal
    committed_out: Decimal
    reserve: Decimal
    safe_to_spend: Decimal
    excludes_planned_savings: bool
    insufficient_data: bool


class CategoryTotal(BaseModel):
    category_id: str
    total: Decimal


class RecentItem(BaseModel):
    kind: str
    id: str
    label: str
    amount: Decimal
    date: str
    status: str


class SummaryOut(BaseModel):
    month: str
    income_received: Decimal
    expenses_paid: Decimal
    net: Decimal
    balances_total: Decimal
    safe_to_spend: SafeToSpendOut
    expense_by_category: list[CategoryTotal]
    budget_overall_percent: float | None
    recent: list[RecentItem]
