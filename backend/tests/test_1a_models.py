from datetime import date
from decimal import Decimal

from app.modules.accounts.models import Account, AccountBalanceSnapshot
from app.modules.categories.models import ExpenseCategory
from app.modules.family.models import FamilyMember
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace


def _mk_workspace(db):
    user = User(email="m@example.com", password_hash="x", full_name="M")
    db.add(user)
    db.flush()
    ws = Workspace(name="W", type="personal", owner_id=user.id)
    db.add(ws)
    db.flush()
    return ws


def test_family_account_category_persist(db_session):
    ws = _mk_workspace(db_session)

    fm = FamilyMember(workspace_id=ws.id, name="Child A", relation="child")
    db_session.add(fm)
    db_session.flush()

    acc = Account(
        workspace_id=ws.id,
        owner_member_id=fm.id,
        name="Savings",
        account_type="savings",
        opening_balance=Decimal("1000.00"),
        current_balance=Decimal("1000.00"),
    )
    db_session.add(acc)
    db_session.flush()

    snap = AccountBalanceSnapshot(
        workspace_id=ws.id, account_id=acc.id, balance=Decimal("1000.00"), effective_date=date.today()
    )
    db_session.add(snap)

    cat = ExpenseCategory(workspace_id=ws.id, name="Grocery", is_default=True)
    db_session.add(cat)
    db_session.flush()

    assert acc.current_balance == Decimal("1000.00")
    assert fm.relation == "child"
    assert cat.status == "active"
