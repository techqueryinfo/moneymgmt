from datetime import date
from decimal import Decimal

from app.modules.accounts.models import Account, AccountBalanceSnapshot
from app.modules.accounts.service import apply_balance_delta
from app.modules.audit.models import AuditLog
from app.modules.audit.service import record_audit
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace


def _ws(db):
    u = User(email="mech@example.com", password_hash="x", full_name="M")
    db.add(u)
    db.flush()
    w = Workspace(name="W", type="personal", owner_id=u.id)
    db.add(w)
    db.flush()
    return w, u


def test_apply_balance_delta_updates_and_snapshots(db_session):
    w, u = _ws(db_session)
    acc = Account(workspace_id=w.id, name="A", account_type="savings",
                  opening_balance=Decimal("100.00"), current_balance=Decimal("100.00"))
    db_session.add(acc)
    db_session.flush()

    snap = apply_balance_delta(db_session, acc, Decimal("50.00"), date.today(),
                               "income", note="salary", ref_type="income", ref_id=acc.id)
    assert acc.current_balance == Decimal("150.00")
    assert snap.balance == Decimal("150.00")
    assert snap.source == "income"
    assert snap.ref_type == "income"

    snap2 = apply_balance_delta(db_session, acc, Decimal("-30.00"), date.today(), "expense")
    assert acc.current_balance == Decimal("120.00")
    assert snap2.balance == Decimal("120.00")


def test_record_audit_writes_row(db_session):
    w, u = _ws(db_session)
    record_audit(db_session, w.id, u.id, "expense", u.id, "posted",
                 {"status": {"old": "planned", "new": "paid"}})
    rows = db_session.query(AuditLog).filter_by(workspace_id=w.id).all()
    assert len(rows) == 1
    assert rows[0].action == "posted"
    assert rows[0].changes["status"]["new"] == "paid"
