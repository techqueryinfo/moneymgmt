from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class BudgetCategoryIn(BaseModel):
    category_id: str
    limit_amount: Decimal = Field(gt=0)


class BudgetCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    period_type: str = Field(pattern="^(month|quarter|year)$")
    period_start: date
    overall_limit: Decimal | None = Field(default=None, gt=0)
    carry_forward: bool = False
    alert_thresholds: list[int] = Field(default_factory=lambda: [70, 90, 100])
    categories: list[BudgetCategoryIn] = Field(default_factory=list)


class BudgetUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    overall_limit: Decimal | None = Field(default=None, gt=0)
    carry_forward: bool | None = None
    alert_thresholds: list[int] | None = None
    categories: list[BudgetCategoryIn] | None = None


class BudgetLineOut(BaseModel):
    category_id: str | None
    limit: Decimal | None
    actual: Decimal
    remaining: Decimal | None
    percent_used: float
    status: str


class BudgetOut(BaseModel):
    id: str
    name: str
    period_type: str
    period_start: date
    overall_limit: Decimal | None
    carry_forward: bool
    alert_thresholds: list[int]
    status: str
    overall: BudgetLineOut
    categories: list[BudgetLineOut]
