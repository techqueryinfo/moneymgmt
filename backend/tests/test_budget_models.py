from datetime import date
from decimal import Decimal

from app.modules.budgets.models import Budget, BudgetCategory
from app.modules.categories.models import ExpenseCategory
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace


def test_budget_models_persist(db_session):
    u = User(email="bud@example.com", password_hash="x", full_name="B")
    db_session.add(u)
    db_session.flush()
    w = Workspace(name="W", type="personal", owner_id=u.id)
    db_session.add(w)
    db_session.flush()
    cat = ExpenseCategory(workspace_id=w.id, name="Grocery")
    db_session.add(cat)
    db_session.flush()

    b = Budget(workspace_id=w.id, name="Dec", period_type="month",
               period_start=date(2026, 12, 1), overall_limit=Decimal("20000.00"))
    db_session.add(b)
    db_session.flush()
    bc = BudgetCategory(workspace_id=w.id, budget_id=b.id, category_id=cat.id,
                        limit_amount=Decimal("5000.00"))
    db_session.add(bc)
    db_session.flush()

    assert b.carry_forward is False
    assert b.alert_thresholds == [70, 90, 100]
    assert bc.limit_amount == Decimal("5000.00")
