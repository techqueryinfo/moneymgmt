from decimal import Decimal

from pydantic import BaseModel, Field

_RELATION = "^(self|spouse|child|parent|other)$"


class FamilyMemberCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    relation: str = Field(default="other", pattern=_RELATION)


class FamilyMemberUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    relation: str | None = Field(default=None, pattern=_RELATION)


class FamilyMemberOut(BaseModel):
    id: str
    name: str
    relation: str
    status: str
    user_id: str | None


class LoanSummaryItem(BaseModel):
    loan_id: str
    loan_name: str
    lender: str
    outstanding_principal: Decimal


class LoansSection(BaseModel):
    total_outstanding: Decimal
    items: list[LoanSummaryItem]


class InvestmentItem(BaseModel):
    investment_id: str
    investment_name: str
    investment_type: str
    invested_amount: Decimal
    current_value: Decimal


class InvestmentsSection(BaseModel):
    total_invested: Decimal
    total_current_value: Decimal
    items: list[InvestmentItem]


class MutualFundsSection(BaseModel):
    total_current_value: Decimal
    folio_count: int


class GoalItem(BaseModel):
    goal_id: str
    goal_name: str
    target_amount: Decimal
    saved_amount: Decimal
    target_date: str | None


class MemberSummaryOut(BaseModel):
    income_received: Decimal
    expenses_paid: Decimal
    net: Decimal
    loans: LoansSection
    investments: InvestmentsSection
    mutual_funds: MutualFundsSection
    savings_goals: list[GoalItem]
