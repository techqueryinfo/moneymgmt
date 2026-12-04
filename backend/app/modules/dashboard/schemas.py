from decimal import Decimal
from typing import Any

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


class UpcomingEventItem(BaseModel):
    event_type: str
    name: str
    due_date: str
    days_until: int
    amount: Decimal | None


class NetWorthWidget(BaseModel):
    total_assets: Decimal
    total_liabilities: Decimal
    net_worth: Decimal


class LoanWidgetItem(BaseModel):
    loan_id: str
    loan_name: str
    outstanding_principal: Decimal
    original_principal: Decimal


class LoansWidget(BaseModel):
    total_outstanding: Decimal
    loans: list[LoanWidgetItem]


class InvestmentWidget(BaseModel):
    total_invested: Decimal
    total_current_value: Decimal
    total_gain_loss: Decimal
    total_gain_pct: Decimal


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
    upcoming_events: list[UpcomingEventItem]
    net_worth: NetWorthWidget
    loans_widget: LoansWidget
    investment_widget: InvestmentWidget
