import uuid
from datetime import date

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.export.service import (
    export_expenses,
    export_income,
    export_income_trend,
    export_insurance,
    export_investment_portfolio,
    export_investments,
    export_loan_payments,
    export_mf_transactions,
)
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/export", tags=["export"])


def _csv_response(content: str, filename: str) -> Response:
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/income")
def export_income_csv(
    workspace_id: uuid.UUID,
    start_date: date | None = None,
    end_date: date | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return _csv_response(export_income(db, workspace_id, start_date, end_date), "income.csv")


@router.get("/expenses")
def export_expenses_csv(
    workspace_id: uuid.UUID,
    start_date: date | None = None,
    end_date: date | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return _csv_response(export_expenses(db, workspace_id, start_date, end_date), "expenses.csv")


@router.get("/loan-payments")
def export_loan_payments_csv(
    workspace_id: uuid.UUID,
    loan_id: uuid.UUID | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return _csv_response(export_loan_payments(db, workspace_id, loan_id), "loan-payments.csv")


@router.get("/insurance")
def export_insurance_csv(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return _csv_response(export_insurance(db, workspace_id), "insurance.csv")


@router.get("/investments")
def export_investments_csv(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return _csv_response(export_investments(db, workspace_id), "investments.csv")


@router.get("/mf-transactions")
def export_mf_transactions_csv(
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return _csv_response(export_mf_transactions(db, workspace_id, folio_id), "mf-transactions.csv")


@router.get("/income-trend")
def export_income_trend_csv(
    workspace_id: uuid.UUID,
    months: int = 12,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    months = max(1, min(months, 24))
    return _csv_response(export_income_trend(db, workspace_id, months), "income-expense-trend.csv")


@router.get("/investment-portfolio")
def export_investment_portfolio_csv(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return _csv_response(export_investment_portfolio(db, workspace_id), "investment-portfolio.csv")
