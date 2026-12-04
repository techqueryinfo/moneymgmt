import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.expenses.models import Expense
from app.modules.income.models import IncomeTransaction
from app.modules.investments.models import Investment
from app.modules.loans.models import Loan, LoanPayment
from app.modules.mutual_funds.models import MutualFundFolio
from app.modules.mutual_funds.service import folio_current_value
from app.modules.savings_goals.models import GoalContribution, SavingsGoal


def member_summary(db: Session, workspace_id: uuid.UUID, member_id: uuid.UUID) -> dict:
    # Income received
    income_total = db.execute(
        select(func.coalesce(func.sum(IncomeTransaction.amount), 0)).where(
            IncomeTransaction.workspace_id == workspace_id,
            IncomeTransaction.received_by_member_id == member_id,
            IncomeTransaction.status == "received",
        )
    ).scalar_one()

    # Expenses paid
    expenses_total = db.execute(
        select(func.coalesce(func.sum(Expense.amount), 0)).where(
            Expense.workspace_id == workspace_id,
            Expense.paid_by_member_id == member_id,
            Expense.status == "paid",
        )
    ).scalar_one()

    # Active loans
    loans = db.execute(
        select(Loan).where(
            Loan.workspace_id == workspace_id,
            Loan.member_id == member_id,
            Loan.status == "active",
        )
    ).scalars().all()
    loans_outstanding = sum((l.outstanding_principal for l in loans), Decimal("0"))
    loans_list = [
        {
            "loan_id": str(l.id),
            "loan_name": l.loan_name,
            "lender": l.lender,
            "outstanding_principal": l.outstanding_principal,
        }
        for l in loans
    ]

    # Investments
    investments = db.execute(
        select(Investment).where(
            Investment.workspace_id == workspace_id,
            Investment.member_id == member_id,
            Investment.status.in_(["active", "matured"]),
        )
    ).scalars().all()
    inv_invested = sum((i.invested_amount for i in investments), Decimal("0"))
    inv_current = sum((i.current_value for i in investments), Decimal("0"))
    investments_list = [
        {
            "investment_id": str(i.id),
            "investment_name": i.investment_name,
            "investment_type": i.investment_type,
            "invested_amount": i.invested_amount,
            "current_value": i.current_value,
        }
        for i in investments
    ]

    # Mutual Fund folios
    folios = db.execute(
        select(MutualFundFolio).where(
            MutualFundFolio.workspace_id == workspace_id,
            MutualFundFolio.member_id == member_id,
            MutualFundFolio.status == "active",
        )
    ).scalars().all()
    mf_current = Decimal("0")
    for folio in folios:
        val = folio_current_value(db, folio.id)
        if val is not None:
            mf_current += val

    # Savings goals
    goals = db.execute(
        select(SavingsGoal).where(
            SavingsGoal.workspace_id == workspace_id,
            SavingsGoal.member_id == member_id,
            SavingsGoal.status == "active",
        )
    ).scalars().all()
    goals_list = []
    for goal in goals:
        saved = db.execute(
            select(func.coalesce(func.sum(GoalContribution.amount), 0)).where(
                GoalContribution.goal_id == goal.id,
                GoalContribution.status == "recorded",
            )
        ).scalar_one()
        goals_list.append({
            "goal_id": str(goal.id),
            "goal_name": goal.goal_name,
            "target_amount": goal.target_amount,
            "saved_amount": Decimal(str(saved)),
            "target_date": goal.target_date.isoformat() if goal.target_date else None,
        })

    return {
        "income_received": Decimal(str(income_total)),
        "expenses_paid": Decimal(str(expenses_total)),
        "net": Decimal(str(income_total)) - Decimal(str(expenses_total)),
        "loans": {
            "total_outstanding": loans_outstanding,
            "items": loans_list,
        },
        "investments": {
            "total_invested": inv_invested,
            "total_current_value": inv_current,
            "items": investments_list,
        },
        "mutual_funds": {
            "total_current_value": mf_current,
            "folio_count": len(folios),
        },
        "savings_goals": goals_list,
    }
