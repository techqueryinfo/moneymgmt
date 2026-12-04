import uuid
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.reports.schemas import (
    CashFlowOut,
    IncomeTrendOut,
    InvestmentPortfolioOut,
    LoanSummaryOut,
)
from app.modules.reports.service import (
    budget_vs_actual,
    cash_flow,
    income_expense_trend,
    investment_portfolio,
    loan_summary,
    net_worth_trend,
)
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/reports", tags=["reports"])

# NOTE: summary routes registered before /{id} to avoid path conflicts


@router.get("/cash-flow", response_model=CashFlowOut)
def cash_flow_report(
    workspace_id: uuid.UUID,
    period_type: str = "month",
    anchor: date | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return cash_flow(db, workspace_id, period_type, anchor or date.today())


@router.get("/income-expense-trend", response_model=IncomeTrendOut)
def income_expense_trend_report(
    workspace_id: uuid.UUID,
    months: int = 6,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    months = max(1, min(months, 24))
    return income_expense_trend(db, workspace_id, months)


@router.get("/loan-summary", response_model=LoanSummaryOut)
def loan_summary_report(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return loan_summary(db, workspace_id)


@router.get("/investment-portfolio", response_model=InvestmentPortfolioOut)
def investment_portfolio_report(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return investment_portfolio(db, workspace_id)


@router.get("/budget-vs-actual")
def budget_vs_actual_report(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return budget_vs_actual(db, workspace_id)


@router.get("/net-worth-trend")
def net_worth_trend_report(
    workspace_id: uuid.UUID,
    months: int = 6,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    months = max(1, min(months, 24))
    return net_worth_trend(db, workspace_id, months)
