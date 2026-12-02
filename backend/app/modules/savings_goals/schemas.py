import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, field_validator


class GoalCreateIn(BaseModel):
    goal_name: str
    target_amount: Decimal
    target_date: date
    description: Optional[str] = None
    member_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None

    @field_validator("target_amount")
    @classmethod
    def positive(cls, v):
        if v <= 0:
            raise ValueError("target_amount must be positive")
        return v


class GoalUpdateIn(BaseModel):
    goal_name: Optional[str] = None
    target_amount: Optional[Decimal] = None
    target_date: Optional[date] = None
    description: Optional[str] = None
    notes: Optional[str] = None


class GoalOut(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    member_id: Optional[uuid.UUID]
    goal_name: str
    description: Optional[str]
    target_amount: Decimal
    target_date: date
    status: str
    notes: Optional[str]
    contributed: Optional[Decimal] = None
    progress_pct: Optional[Decimal] = None
    remaining: Optional[Decimal] = None
    days_left: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ContributionCreateIn(BaseModel):
    contribution_date: date
    amount: Decimal
    account_id: uuid.UUID
    notes: Optional[str] = None

    @field_validator("amount")
    @classmethod
    def positive(cls, v):
        if v <= 0:
            raise ValueError("amount must be positive")
        return v


class ContributionOut(BaseModel):
    id: uuid.UUID
    goal_id: uuid.UUID
    account_id: uuid.UUID
    contribution_date: date
    amount: Decimal
    status: str
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
