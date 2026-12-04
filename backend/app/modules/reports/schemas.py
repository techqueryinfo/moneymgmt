from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class CategoryTotal(BaseModel):
    category_id: str
    total: Decimal


class IncomeTypeTotal(BaseModel):
    income_type: str
    total: Decimal


class CashFlowOut(BaseModel):
    period_start: date
    period_end: date
    income_received: Decimal
    expenses_paid: Decimal
    net: Decimal
    by_category: list[CategoryTotal]
    income_by_type: list[IncomeTypeTotal]


class MonthlyTrendItem(BaseModel):
    month: str
    income: Decimal
    expenses: Decimal
    net: Decimal


class IncomeTrendOut(BaseModel):
    months: list[MonthlyTrendItem]


class LoanSummaryItem(BaseModel):
    loan_id: str
    loan_name: str
    lender: str
    loan_type: str
    status: str
    original_principal: Decimal
    outstanding_principal: Decimal
    total_paid: Decimal
    principal_paid: Decimal
    interest_paid: Decimal
    prepaid_principal: Decimal
    total_principal_repaid: Decimal
    repayment_pct: Decimal


class LoanSummaryOut(BaseModel):
    loans: list[LoanSummaryItem]
    total_outstanding: Decimal
    total_interest_paid: Decimal


class PortfolioTypeItem(BaseModel):
    investment_type: str
    count: int
    total_invested: Decimal
    total_current_value: Decimal
    gain_loss: Decimal
    gain_pct: Decimal


class InvestmentPortfolioOut(BaseModel):
    by_type: list[PortfolioTypeItem]
    total_invested: Decimal
    total_current_value: Decimal
    total_gain_loss: Decimal
    total_gain_pct: Decimal
