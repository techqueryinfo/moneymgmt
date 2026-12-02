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
