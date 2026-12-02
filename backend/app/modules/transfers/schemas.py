from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class TransferCreateIn(BaseModel):
    from_account_id: str
    to_account_id: str
    amount: Decimal = Field(gt=0)
    transfer_date: date
    description: str | None = None


class TransferOut(BaseModel):
    id: str
    from_account_id: str
    to_account_id: str
    amount: Decimal
    transfer_date: date
    description: str | None
    status: str
