from datetime import date
from decimal import Decimal

from app.modules.accounts.models import Account
from app.modules.audit.models import AuditLog
from app.modules.categories.models import ExpenseCategory
from app.modules.expenses.models import Expense, ExpenseAllocation
from app.modules.family.models import FamilyMember
from app.modules.income.models import IncomeTransaction
from app.modules.transfers.models import Transfer
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace


def _ws(db):
    u = User(email="b@example.com", password_hash="x", full_name="B")
    db.add(u)
    db.flush()
    w = Workspace(name="W", type="personal", owner_id=u.id)
    db.add(w)
    db.flush()
    return w, u


def test_1b_tables_persist(db_session):
    w, u = _ws(db_session)
    m = FamilyMember(workspace_id=w.id, name="Self", relation="self")
    cat = ExpenseCategory(workspace_id=w.id, name="Food")
    a1 = Account(workspace_id=w.id, name="A1", account_type="savings",
                 opening_balance=Decimal("0"), current_balance=Decimal("0"))
    a2 = Account(workspace_id=w.id, name="A2", account_type="savings",
                 opening_balance=Decimal("0"), current_balance=Decimal("0"))
    db_session.add_all([m, cat, a1, a2])
    db_session.flush()

    inc = IncomeTransaction(workspace_id=w.id, name="Salary", income_type="salary",
                            amount=Decimal("1000.00"), status="expected")
    exp = Expense(workspace_id=w.id, category_id=cat.id, amount=Decimal("300.00"),
                  expense_date=date.today(), status="planned")
    db_session.add_all([inc, exp])
    db_session.flush()

    alloc = ExpenseAllocation(workspace_id=w.id, expense_id=exp.id, member_id=m.id,
                              amount=Decimal("300.00"))
    tr = Transfer(workspace_id=w.id, from_account_id=a1.id, to_account_id=a2.id,
                  amount=Decimal("100.00"), transfer_date=date.today())
    log = AuditLog(workspace_id=w.id, actor_user_id=u.id, entity_type="expense",
                   entity_id=exp.id, action="posted", changes={"status": {"old": "planned", "new": "paid"}})
    db_session.add_all([alloc, tr, log])
    db_session.flush()

    assert inc.status == "expected"
    assert alloc.amount == Decimal("300.00")
    assert tr.status == "completed"
    assert log.changes["status"]["new"] == "paid"
