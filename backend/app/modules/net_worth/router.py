import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_workspace_access
from app.modules.accounts.repository import list_accounts
from app.modules.auth.dependencies import get_current_user
from app.modules.investments.repository import list_investments
from app.modules.loans.repository import list_loans
from app.modules.mutual_funds.repository import list_folios
from app.modules.mutual_funds.service import folio_current_value
from app.modules.savings_goals.repository import list_contributions, list_goals

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/net-worth", tags=["net-worth"])


@router.get("")
def net_worth_snapshot(
    workspace_id: uuid.UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    require_workspace_access(workspace_id, user, db, min_role="viewer")

    # Accounts
    accounts_total = sum(
        (a.current_balance for a in list_accounts(db, workspace_id)),
        Decimal("0"),
    )

    # Mutual Funds (only folios with NAV data)
    mf_total = Decimal("0")
    for folio in list_folios(db, workspace_id, status="active"):
        val = folio_current_value(db, folio.id)
        if val is not None:
            mf_total += val

    # Other investments (active + matured)
    inv_total = sum(
        (i.current_value for i in list_investments(db, workspace_id) if i.status in ("active", "matured")),
        Decimal("0"),
    )

    # Savings goals — sum contributions for active goals
    goals_total = Decimal("0")
    for goal in list_goals(db, workspace_id, status="active"):
        goals_total += sum(
            (c.amount for c in list_contributions(db, goal.id) if c.status == "recorded"),
            Decimal("0"),
        )

    # Liabilities — outstanding loans
    loans_total = sum(
        (loan.outstanding_principal for loan in list_loans(db, workspace_id, status="active")),
        Decimal("0"),
    )

    total_assets = accounts_total + mf_total + inv_total + goals_total
    net_worth = total_assets - loans_total

    return {
        "assets": {
            "accounts": accounts_total,
            "mutual_funds": mf_total,
            "investments": inv_total,
            "goals": goals_total,
            "total": total_assets,
        },
        "liabilities": {
            "loans": loans_total,
            "total": loans_total,
        },
        "net_worth": net_worth,
    }
