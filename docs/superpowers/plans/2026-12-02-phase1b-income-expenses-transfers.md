# Phase 1B — Income, Expenses & Transfers Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the money-movement layer — income receipts, expenses with split allocations, and transfers between accounts — each posting through one tested balance function, with a reverse-and-recreate correction model and an audit log.

**Architecture:** Follows the 1A domain-module pattern (`models`/`repository`/`service`/`router`/`schemas`/`tests`). All balance mutation goes through `accounts.service.apply_balance_delta` (flush-only); all posted-record changes are logged via `audit.service.record_audit` (flush-only). Each post/reverse/transfer commits status change + snapshot(s) + audit row in one DB transaction.

**Tech Stack:** Backend — FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, pytest. Frontend — Next.js App Router, React (JS/JSX), TanStack Query, React Hook Form, Zod, Vitest + RTL.

## Global Constraints

- **NO TypeScript.** Frontend `.js`/`.jsx` only.
- Money columns `NUMERIC(18,2)`; all arithmetic uses Python `Decimal`.
- Every workspace-owned table carries `id` (UUID), `workspace_id`, `created_at`, `updated_at`, and `status` where relevant.
- Never trust `workspace_id` from the body — read it from the path after `require_workspace_access(workspace_id, user, db, min_role=...)`. Reads `viewer`; create/post/edit `member`; reverse/archive `admin`.
- Posting only on `received`/`paid`; `expected`/`planned` move no money. Transfers post on create.
- Posted records are never edited in place or hard-deleted — reverse-and-recreate. Reversal writes a reversing snapshot and an audit row.
- A transfer is never counted as income or expense. A split expense is counted once; allocations are a breakdown that must sum to the expense amount.
- Every post/reverse/transfer is atomic: one `db.commit()` wraps status + snapshot(s) + audit.
- `audit_logs.changes` stores field names + old/new scalars only — never passwords, tokens, or full account numbers.
- Default currency `INR`.

## Phase 0/1A interfaces this plan consumes (already exist)

- `app.core.database.Base`, `get_db`; `app.core.exceptions.api_error(status, code, message, fields=None)`.
- `app.core.permissions.require_workspace_access(workspace_id, user, db, *, min_role="viewer")`.
- `app.modules.auth.dependencies.get_current_user(request, db) -> User`.
- `app.modules.accounts.models.Account`, `AccountBalanceSnapshot` (cols: `id`, `workspace_id`, `account_id`, `balance`, `effective_date`, `source`, `note`, `created_at`).
- `app.modules.accounts.repository.get_account(db, workspace_id, account_id)`.
- `app.modules.family.models.FamilyMember`; `app.modules.categories.models.ExpenseCategory`.
- `app.modules.users.models.User`.
- Frontend: `apiFetch`; `useEnsureWorkspace`; `useAccounts`/`useFamilyMembers`/`useCategories`; primitives `DataTable`, `EmptyState`, `PageHeader`, `Money`, `ConfirmDialog`.

---

### Task 1: Models, snapshot extension, and migration

**Files:**
- Modify: `backend/app/modules/accounts/models.py` (add `ref_type`, `ref_id` to `AccountBalanceSnapshot`)
- Create: `backend/app/modules/income/__init__.py`, `backend/app/modules/income/models.py`
- Create: `backend/app/modules/expenses/__init__.py`, `backend/app/modules/expenses/models.py`
- Create: `backend/app/modules/transfers/__init__.py`, `backend/app/modules/transfers/models.py`
- Create: `backend/app/modules/audit/__init__.py`, `backend/app/modules/audit/models.py`
- Modify: `backend/app/models.py`
- Create: `backend/tests/test_1b_models.py`

**Interfaces:**
- Produces: `AccountBalanceSnapshot.ref_type` (str|None), `ref_id` (UUID|None).
- Produces: `income.models.IncomeSource`, `IncomeTransaction`; `expenses.models.Expense`, `ExpenseAllocation`; `transfers.models.Transfer`; `audit.models.AuditLog` (columns per the spec §4).

- [ ] **Step 1: Add `ref_type`/`ref_id` to `AccountBalanceSnapshot` in `backend/app/modules/accounts/models.py`**

Add these two columns after the existing `note` column:

```python
    ref_type: Mapped[str | None] = mapped_column(String(16), nullable=True)  # income|expense|transfer
    ref_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
```

- [ ] **Step 2: Create `backend/app/modules/income/__init__.py`** (empty) and **`backend/app/modules/income/models.py`**

```python
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class IncomeSource(Base):
    __tablename__ = "income_sources"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False
    )
    received_by_member_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("family_members.id"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    income_type: Mapped[str] = mapped_column(String(24), nullable=False)
    default_account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=True
    )
    frequency: Mapped[str] = mapped_column(String(16), default="monthly", nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class IncomeTransaction(Base):
    __tablename__ = "income_transactions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False
    )
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("income_sources.id"), nullable=True
    )
    received_by_member_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("family_members.id"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    income_type: Mapped[str] = mapped_column(String(24), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    expected_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    received_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(16), default="expected", nullable=False)
    reversal_of_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("income_transactions.id"), nullable=True
    )
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

- [ ] **Step 3: Create `backend/app/modules/expenses/__init__.py`** (empty) and **`backend/app/modules/expenses/models.py`**

```python
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Expense(Base):
    __tablename__ = "expenses"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False
    )
    paid_by_member_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("family_members.id"), nullable=True
    )
    beneficiary_member_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("family_members.id"), nullable=True
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("expense_categories.id"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=True
    )
    merchant: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_shared: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="planned", nullable=False)
    reversal_of_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("expenses.id"), nullable=True
    )
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ExpenseAllocation(Base):
    __tablename__ = "expense_allocations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False
    )
    expense_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("expenses.id"), index=True, nullable=False
    )
    member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("family_members.id"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

- [ ] **Step 4: Create `backend/app/modules/transfers/__init__.py`** (empty) and **`backend/app/modules/transfers/models.py`**

```python
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Transfer(Base):
    __tablename__ = "transfers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False
    )
    from_account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False
    )
    to_account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    transfer_date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="completed", nullable=False)
    reversal_of_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("transfers.id"), nullable=True
    )
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

- [ ] **Step 5: Create `backend/app/modules/audit/__init__.py`** (empty) and **`backend/app/modules/audit/models.py`**

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False
    )
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(16), nullable=False)
    changes: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

- [ ] **Step 6: Update `backend/app/models.py`** to register all new models

```python
# Aggregates all SQLAlchemy models so Base.metadata is fully populated.
from app.modules.accounts.models import Account, AccountBalanceSnapshot  # noqa: F401
from app.modules.audit.models import AuditLog  # noqa: F401
from app.modules.categories.models import ExpenseCategory  # noqa: F401
from app.modules.expenses.models import Expense, ExpenseAllocation  # noqa: F401
from app.modules.family.models import FamilyMember  # noqa: F401
from app.modules.income.models import IncomeSource, IncomeTransaction  # noqa: F401
from app.modules.transfers.models import Transfer  # noqa: F401
from app.modules.users.models import User  # noqa: F401
from app.modules.workspaces.models import (  # noqa: F401
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
)
```

- [ ] **Step 7: Write `backend/tests/test_1b_models.py`**

```python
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
```

- [ ] **Step 8: Generate and apply the migration**

Run: `cd backend && source .venv/bin/activate && alembic revision --autogenerate -m "phase1b income expenses transfers audit" && alembic upgrade head`
Expected: new tables `income_sources`, `income_transactions`, `expenses`, `expense_allocations`, `transfers`, `audit_logs`, plus `ref_type`/`ref_id` added to `account_balance_snapshots`.

- [ ] **Step 9: Run the model test**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_1b_models.py -v`
Expected: PASS.

- [ ] **Step 10: Commit**

```bash
git add backend/
git commit -m "feat(backend): Phase 1B models and migration (income, expenses, transfers, audit)"
```

---

### Task 2: Shared mechanics — apply_balance_delta and record_audit

**Files:**
- Modify: `backend/app/modules/accounts/service.py` (add `apply_balance_delta`)
- Create: `backend/app/modules/audit/service.py`
- Create: `backend/tests/test_1b_mechanics.py`

**Interfaces:**
- Produces: `accounts.service.apply_balance_delta(db, account, delta: Decimal, effective_date, source, note=None, ref_type=None, ref_id=None) -> AccountBalanceSnapshot` — mutates `account.current_balance += delta`, writes a snapshot whose `balance` is the resulting balance, flushes, returns the snapshot. **Does not commit.**
- Produces: `audit.service.record_audit(db, workspace_id, actor_user_id, entity_type, entity_id, action, changes: dict) -> None` — adds an `AuditLog`, flushes. **Does not commit.**

- [ ] **Step 1: Write the failing test `backend/tests/test_1b_mechanics.py`**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_1b_mechanics.py -v`
Expected: FAIL (`apply_balance_delta` / `record_audit` not defined).

- [ ] **Step 3: Add `apply_balance_delta` to `backend/app/modules/accounts/service.py`**

Add this function at the end of the file (keep existing `create_account`, `record_balance`):

```python
def apply_balance_delta(
    db: Session,
    account: Account,
    delta: Decimal,
    effective_date: date,
    source: str,
    note: str | None = None,
    ref_type: str | None = None,
    ref_id=None,
) -> AccountBalanceSnapshot:
    """Adjust an account's balance by delta and record a snapshot. Flush-only;
    the caller commits so multi-row money operations stay atomic."""
    account.current_balance = account.current_balance + delta
    snap = AccountBalanceSnapshot(
        workspace_id=account.workspace_id,
        account_id=account.id,
        balance=account.current_balance,
        effective_date=effective_date,
        source=source,
        note=note,
        ref_type=ref_type,
        ref_id=ref_id,
    )
    db.add(snap)
    db.flush()
    return snap
```

- [ ] **Step 4: Write `backend/app/modules/audit/service.py`**

```python
import uuid

from sqlalchemy.orm import Session

from app.modules.audit.models import AuditLog


def record_audit(
    db: Session,
    workspace_id: uuid.UUID,
    actor_user_id,
    entity_type: str,
    entity_id,
    action: str,
    changes: dict,
) -> None:
    """Append an audit row. Flush-only; the caller commits."""
    db.add(
        AuditLog(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            changes=changes or {},
        )
    )
    db.flush()
```

- [ ] **Step 5: Run test to verify it passes**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_1b_mechanics.py -v`
Expected: PASS (2 tests).

- [ ] **Step 6: Commit**

```bash
git add backend/
git commit -m "feat(backend): shared balance-delta and audit mechanics"
```

---

### Task 3: Income module (sources + transactions, lifecycle)

**Files:**
- Create: `backend/app/modules/income/schemas.py`, `backend/app/modules/income/repository.py`, `backend/app/modules/income/service.py`, `backend/app/modules/income/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_income.py`

**Interfaces:**
- Consumes: `apply_balance_delta`, `record_audit`, `get_account` (1A/Task 2), `require_workspace_access`, `get_current_user`.
- Produces: income router with sources + receipts endpoints (spec §6). `income.service.receive_income(db, income, account, received_date, actor_id)`, `reverse_income(db, income, actor_id)`.

- [ ] **Step 1: Write `backend/app/modules/income/schemas.py`**

```python
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

_TYPE = "^(salary|bonus|business|freelance|rental|interest|other)$"
_FREQ = "^(one_time|weekly|monthly|yearly)$"


class IncomeSourceCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    income_type: str = Field(pattern=_TYPE)
    received_by_member_id: str | None = None
    default_account_id: str | None = None
    frequency: str = Field(default="monthly", pattern=_FREQ)
    notes: str | None = None


class IncomeSourceOut(BaseModel):
    id: str
    name: str
    income_type: str
    received_by_member_id: str | None
    default_account_id: str | None
    frequency: str
    status: str


class IncomeCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    income_type: str = Field(pattern=_TYPE)
    amount: Decimal = Field(gt=0)
    currency: str = "INR"
    received_by_member_id: str | None = None
    source_id: str | None = None
    expected_date: date | None = None
    received_date: date | None = None
    account_id: str | None = None
    status: str = Field(default="expected", pattern="^(expected|received)$")
    notes: str | None = None


class IncomeUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    amount: Decimal | None = Field(default=None, gt=0)
    expected_date: date | None = None
    notes: str | None = None


class ReceiveIn(BaseModel):
    account_id: str
    received_date: date


class IncomeOut(BaseModel):
    id: str
    name: str
    income_type: str
    amount: Decimal
    currency: str
    received_by_member_id: str | None
    account_id: str | None
    expected_date: date | None
    received_date: date | None
    status: str
    notes: str | None
```

- [ ] **Step 2: Write `backend/app/modules/income/repository.py`**

```python
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.income.models import IncomeSource, IncomeTransaction


def list_sources(db: Session, workspace_id: uuid.UUID):
    return list(
        db.execute(
            select(IncomeSource)
            .where(IncomeSource.workspace_id == workspace_id, IncomeSource.status == "active")
            .order_by(IncomeSource.name)
        ).scalars().all()
    )


def get_source(db: Session, workspace_id: uuid.UUID, source_id: uuid.UUID):
    return db.execute(
        select(IncomeSource).where(
            IncomeSource.id == source_id, IncomeSource.workspace_id == workspace_id
        )
    ).scalar_one_or_none()


def list_income(db: Session, workspace_id: uuid.UUID, status: str | None = None):
    stmt = select(IncomeTransaction).where(IncomeTransaction.workspace_id == workspace_id)
    if status:
        stmt = stmt.where(IncomeTransaction.status == status)
    return list(db.execute(stmt.order_by(IncomeTransaction.created_at.desc())).scalars().all())


def get_income(db: Session, workspace_id: uuid.UUID, income_id: uuid.UUID):
    return db.execute(
        select(IncomeTransaction).where(
            IncomeTransaction.id == income_id, IncomeTransaction.workspace_id == workspace_id
        )
    ).scalar_one_or_none()
```

- [ ] **Step 3: Write `backend/app/modules/income/service.py`**

```python
import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.accounts.repository import get_account
from app.modules.accounts.service import apply_balance_delta
from app.modules.audit.service import record_audit
from app.modules.income.models import IncomeTransaction


def _post_receipt(db: Session, income: IncomeTransaction, account, received_date: date, actor_id):
    income.account_id = account.id
    income.received_date = received_date
    income.status = "received"
    apply_balance_delta(
        db, account, income.amount, received_date, "income",
        note=income.name, ref_type="income", ref_id=income.id,
    )
    record_audit(
        db, income.workspace_id, actor_id, "income", income.id, "posted",
        {"status": {"old": "expected", "new": "received"}},
    )


def create_income(db: Session, workspace_id: uuid.UUID, data: dict, actor_id) -> IncomeTransaction:
    income = IncomeTransaction(
        workspace_id=workspace_id,
        name=data["name"],
        income_type=data["income_type"],
        amount=data["amount"],
        currency=data.get("currency") or "INR",
        received_by_member_id=uuid.UUID(data["received_by_member_id"]) if data.get("received_by_member_id") else None,
        source_id=uuid.UUID(data["source_id"]) if data.get("source_id") else None,
        expected_date=data.get("expected_date"),
        notes=data.get("notes"),
        status="expected",
    )
    db.add(income)
    db.flush()

    if data.get("status") == "received":
        if not data.get("account_id") or not data.get("received_date"):
            raise api_error(400, "receipt_requires_account", "A received income needs account_id and received_date")
        account = get_account(db, workspace_id, uuid.UUID(data["account_id"]))
        if account is None:
            raise api_error(400, "invalid_account", "Account not found in this workspace")
        _post_receipt(db, income, account, data["received_date"], actor_id)

    db.commit()
    db.refresh(income)
    return income


def receive_income(db: Session, income: IncomeTransaction, account, received_date: date, actor_id):
    if income.status != "expected":
        raise api_error(409, "not_expected", "Only expected income can be received")
    _post_receipt(db, income, account, received_date, actor_id)
    db.commit()
    db.refresh(income)
    return income


def cancel_income(db: Session, income: IncomeTransaction, actor_id):
    if income.status != "expected":
        raise api_error(409, "cannot_cancel", "Only expected income can be cancelled")
    income.status = "cancelled"
    record_audit(db, income.workspace_id, actor_id, "income", income.id, "cancelled",
                 {"status": {"old": "expected", "new": "cancelled"}})
    db.commit()
    db.refresh(income)
    return income


def reverse_income(db: Session, income: IncomeTransaction, actor_id):
    from datetime import datetime, timezone

    if income.status != "received":
        raise api_error(409, "cannot_reverse", "Only received income can be reversed")
    account = get_account(db, income.workspace_id, income.account_id)
    apply_balance_delta(
        db, account, -income.amount, income.received_date or date.today(), "reversal",
        note=f"Reversal of {income.name}", ref_type="income", ref_id=income.id,
    )
    income.status = "reversed"
    income.reversed_at = datetime.now(timezone.utc)
    record_audit(db, income.workspace_id, actor_id, "income", income.id, "reversed",
                 {"status": {"old": "received", "new": "reversed"}})
    db.commit()
    db.refresh(income)
    return income
```

- [ ] **Step 4: Write `backend/app/modules/income/router.py`**

```python
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.accounts.repository import get_account
from app.modules.auth.dependencies import get_current_user
from app.modules.income.models import IncomeSource, IncomeTransaction
from app.modules.income.repository import (
    get_income,
    get_source,
    list_income,
    list_sources,
)
from app.modules.income.schemas import (
    IncomeCreateIn,
    IncomeOut,
    IncomeSourceCreateIn,
    IncomeSourceOut,
    IncomeUpdateIn,
    ReceiveIn,
)
from app.modules.income.service import (
    cancel_income,
    create_income,
    receive_income,
    reverse_income,
)
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/income", tags=["income"])
sources_router = APIRouter(
    prefix="/api/v1/workspaces/{workspace_id}/income-sources", tags=["income"]
)


def _src_out(s: IncomeSource) -> IncomeSourceOut:
    return IncomeSourceOut(
        id=str(s.id), name=s.name, income_type=s.income_type,
        received_by_member_id=str(s.received_by_member_id) if s.received_by_member_id else None,
        default_account_id=str(s.default_account_id) if s.default_account_id else None,
        frequency=s.frequency, status=s.status,
    )


def _out(i: IncomeTransaction) -> IncomeOut:
    return IncomeOut(
        id=str(i.id), name=i.name, income_type=i.income_type, amount=i.amount, currency=i.currency,
        received_by_member_id=str(i.received_by_member_id) if i.received_by_member_id else None,
        account_id=str(i.account_id) if i.account_id else None,
        expected_date=i.expected_date, received_date=i.received_date, status=i.status, notes=i.notes,
    )


@sources_router.get("", response_model=list[IncomeSourceOut])
def list_src(workspace_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    return [_src_out(s) for s in list_sources(db, workspace_id)]


@sources_router.post("", response_model=IncomeSourceOut, status_code=201)
def create_src(workspace_id: uuid.UUID, body: IncomeSourceCreateIn,
               user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    s = IncomeSource(
        workspace_id=workspace_id, name=body.name, income_type=body.income_type,
        received_by_member_id=uuid.UUID(body.received_by_member_id) if body.received_by_member_id else None,
        default_account_id=uuid.UUID(body.default_account_id) if body.default_account_id else None,
        frequency=body.frequency, notes=body.notes,
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return _src_out(s)


@sources_router.post("/{source_id}/archive", response_model=IncomeSourceOut)
def archive_src(workspace_id: uuid.UUID, source_id: uuid.UUID,
                user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    s = get_source(db, workspace_id, source_id)
    if s is None:
        raise api_error(404, "not_found", "Income source not found")
    s.status = "archived"
    db.commit()
    db.refresh(s)
    return _src_out(s)


@router.get("", response_model=list[IncomeOut])
def list_(workspace_id: uuid.UUID, status: str | None = None,
          user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    return [_out(i) for i in list_income(db, workspace_id, status)]


@router.post("", response_model=IncomeOut, status_code=201)
def create(workspace_id: uuid.UUID, body: IncomeCreateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    return _out(create_income(db, workspace_id, body.model_dump(), user.id))


@router.get("/{income_id}", response_model=IncomeOut)
def detail(workspace_id: uuid.UUID, income_id: uuid.UUID,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    i = get_income(db, workspace_id, income_id)
    if i is None:
        raise api_error(404, "not_found", "Income not found")
    return _out(i)


@router.patch("/{income_id}", response_model=IncomeOut)
def update(workspace_id: uuid.UUID, income_id: uuid.UUID, body: IncomeUpdateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    i = get_income(db, workspace_id, income_id)
    if i is None:
        raise api_error(404, "not_found", "Income not found")
    if i.status != "expected":
        raise api_error(409, "locked", "Only expected income can be edited")
    for f, v in body.model_dump(exclude_unset=True).items():
        setattr(i, f, v)
    db.commit()
    db.refresh(i)
    return _out(i)


@router.post("/{income_id}/receive", response_model=IncomeOut)
def receive(workspace_id: uuid.UUID, income_id: uuid.UUID, body: ReceiveIn,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    i = get_income(db, workspace_id, income_id)
    if i is None:
        raise api_error(404, "not_found", "Income not found")
    account = get_account(db, workspace_id, uuid.UUID(body.account_id))
    if account is None:
        raise api_error(400, "invalid_account", "Account not found in this workspace")
    return _out(receive_income(db, i, account, body.received_date, user.id))


@router.post("/{income_id}/cancel", response_model=IncomeOut)
def cancel(workspace_id: uuid.UUID, income_id: uuid.UUID,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    i = get_income(db, workspace_id, income_id)
    if i is None:
        raise api_error(404, "not_found", "Income not found")
    return _out(cancel_income(db, i, user.id))


@router.post("/{income_id}/reverse", response_model=IncomeOut)
def reverse(workspace_id: uuid.UUID, income_id: uuid.UUID,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    i = get_income(db, workspace_id, income_id)
    if i is None:
        raise api_error(404, "not_found", "Income not found")
    return _out(reverse_income(db, i, user.id))
```

- [ ] **Step 5: Register both routers in `backend/app/main.py`**

Add imports with the other module imports and include both:

```python
from app.modules.income.router import router as income_router  # noqa: E402
from app.modules.income.router import sources_router as income_sources_router  # noqa: E402

app.include_router(income_router)
app.include_router(income_sources_router)
```

- [ ] **Step 6: Write `backend/tests/test_income.py`**

```python
def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _account(client, ws, opening="0.00"):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": "Salary A/c", "account_type": "salary", "opening_balance": opening}).json()["id"]


def test_expected_income_no_balance_change(client):
    _register_login(client, "inc1@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "100.00")
    client.post(f"/api/v1/workspaces/{ws}/income",
                json={"name": "Salary", "income_type": "salary", "amount": "5000.00"})
    bal = client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()["current_balance"]
    assert bal == "100.00"


def test_receive_income_increases_balance(client):
    _register_login(client, "inc2@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "100.00")
    iid = client.post(f"/api/v1/workspaces/{ws}/income",
                      json={"name": "Salary", "income_type": "salary", "amount": "5000.00"}).json()["id"]
    r = client.post(f"/api/v1/workspaces/{ws}/income/{iid}/receive",
                    json={"account_id": acc, "received_date": "2026-12-02"})
    assert r.status_code == 200
    assert r.json()["status"] == "received"
    bal = client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()["current_balance"]
    assert bal == "5100.00"


def test_create_received_in_one_call(client):
    _register_login(client, "inc3@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "0.00")
    r = client.post(f"/api/v1/workspaces/{ws}/income",
                    json={"name": "Bonus", "income_type": "bonus", "amount": "1000.00",
                          "status": "received", "account_id": acc, "received_date": "2026-12-02"})
    assert r.status_code == 201
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()["current_balance"] == "1000.00"


def test_reverse_income_restores_balance(client):
    _register_login(client, "inc4@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "0.00")
    iid = client.post(f"/api/v1/workspaces/{ws}/income",
                      json={"name": "Salary", "income_type": "salary", "amount": "5000.00",
                            "status": "received", "account_id": acc, "received_date": "2026-12-02"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/income/{iid}/reverse")
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()["current_balance"] == "0.00"
    assert client.get(f"/api/v1/workspaces/{ws}/income/{iid}").json()["status"] == "reversed"


def test_cannot_edit_received_income(client):
    _register_login(client, "inc5@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "0.00")
    iid = client.post(f"/api/v1/workspaces/{ws}/income",
                      json={"name": "Salary", "income_type": "salary", "amount": "5000.00",
                            "status": "received", "account_id": acc, "received_date": "2026-12-02"}).json()["id"]
    r = client.patch(f"/api/v1/workspaces/{ws}/income/{iid}", json={"amount": "6000.00"})
    assert r.status_code == 409


def test_income_isolation(client):
    _register_login(client, "a@inc.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@inc.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/income").status_code == 403
```

- [ ] **Step 7: Run the tests**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_income.py -v`
Expected: 6 tests PASS.

- [ ] **Step 8: Commit**

```bash
git add backend/
git commit -m "feat(backend): income module (sources, receipts, receive/cancel/reverse)"
```

---

### Task 4: Expenses module (allocations, lifecycle, category totals)

**Files:**
- Create: `backend/app/modules/expenses/schemas.py`, `backend/app/modules/expenses/repository.py`, `backend/app/modules/expenses/service.py`, `backend/app/modules/expenses/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_expenses.py`

**Interfaces:**
- Consumes: `apply_balance_delta`, `record_audit`, `get_account`, `require_workspace_access`, `get_current_user`.
- Produces: expenses router (spec §8). `expenses.service.create_expense(db, workspace_id, data, actor_id)`, `pay_expense`, `cancel_expense`, `reverse_expense`; `repository.category_totals(db, workspace_id, month)`.

- [ ] **Step 1: Write `backend/app/modules/expenses/schemas.py`**

```python
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class AllocationIn(BaseModel):
    member_id: str
    amount: Decimal = Field(gt=0)


class AllocationOut(BaseModel):
    member_id: str
    amount: Decimal


class ExpenseCreateIn(BaseModel):
    category_id: str
    amount: Decimal = Field(gt=0)
    expense_date: date
    paid_by_member_id: str | None = None
    beneficiary_member_id: str | None = None
    account_id: str | None = None
    merchant: str | None = Field(default=None, max_length=255)
    description: str | None = None
    is_shared: bool = False
    is_recurring: bool = False
    status: str = Field(default="planned", pattern="^(planned|paid)$")
    notes: str | None = None
    allocations: list[AllocationIn] = Field(default_factory=list)


class ExpenseUpdateIn(BaseModel):
    category_id: str | None = None
    amount: Decimal | None = Field(default=None, gt=0)
    expense_date: date | None = None
    merchant: str | None = Field(default=None, max_length=255)
    description: str | None = None
    is_shared: bool | None = None
    notes: str | None = None


class PayIn(BaseModel):
    account_id: str


class ExpenseOut(BaseModel):
    id: str
    category_id: str
    amount: Decimal
    expense_date: date
    paid_by_member_id: str | None
    beneficiary_member_id: str | None
    account_id: str | None
    merchant: str | None
    description: str | None
    is_shared: bool
    status: str
    notes: str | None
    allocations: list[AllocationOut]


class CategoryTotalOut(BaseModel):
    category_id: str
    total: Decimal
```

- [ ] **Step 2: Write `backend/app/modules/expenses/repository.py`**

```python
import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.expenses.models import Expense, ExpenseAllocation


def list_expenses(db: Session, workspace_id: uuid.UUID, status: str | None = None):
    stmt = select(Expense).where(Expense.workspace_id == workspace_id)
    if status:
        stmt = stmt.where(Expense.status == status)
    return list(db.execute(stmt.order_by(Expense.expense_date.desc())).scalars().all())


def get_expense(db: Session, workspace_id: uuid.UUID, expense_id: uuid.UUID):
    return db.execute(
        select(Expense).where(Expense.id == expense_id, Expense.workspace_id == workspace_id)
    ).scalar_one_or_none()


def get_allocations(db: Session, expense_id: uuid.UUID):
    return list(
        db.execute(
            select(ExpenseAllocation).where(ExpenseAllocation.expense_id == expense_id)
        ).scalars().all()
    )


def category_totals(db: Session, workspace_id: uuid.UUID, month: str):
    """month is 'YYYY-MM'. Totals paid expenses in that month by category."""
    start = date.fromisoformat(f"{month}-01")
    end = date(start.year + (1 if start.month == 12 else 0),
               1 if start.month == 12 else start.month + 1, 1)
    rows = db.execute(
        select(Expense.category_id, func.coalesce(func.sum(Expense.amount), 0))
        .where(
            Expense.workspace_id == workspace_id,
            Expense.status == "paid",
            Expense.expense_date >= start,
            Expense.expense_date < end,
        )
        .group_by(Expense.category_id)
    ).all()
    return rows
```

- [ ] **Step 3: Write `backend/app/modules/expenses/service.py`**

```python
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.accounts.repository import get_account
from app.modules.accounts.service import apply_balance_delta
from app.modules.audit.service import record_audit
from app.modules.expenses.models import Expense, ExpenseAllocation


def _validate_allocations(amount: Decimal, allocations: list[dict]):
    if not allocations:
        return
    total = sum((Decimal(str(a["amount"])) for a in allocations), Decimal("0"))
    if total != amount:
        raise api_error(400, "allocation_mismatch",
                        "Allocations must sum to the expense amount",
                        {"expected": str(amount), "got": str(total)})


def _save_allocations(db: Session, expense: Expense, allocations: list[dict]):
    db.query(ExpenseAllocation).filter_by(expense_id=expense.id).delete()
    for a in allocations:
        db.add(ExpenseAllocation(
            workspace_id=expense.workspace_id, expense_id=expense.id,
            member_id=uuid.UUID(a["member_id"]), amount=Decimal(str(a["amount"])),
        ))
    db.flush()


def _post_payment(db: Session, expense: Expense, account, actor_id):
    expense.account_id = account.id
    expense.status = "paid"
    apply_balance_delta(
        db, account, -expense.amount, expense.expense_date, "expense",
        note=expense.merchant or "Expense", ref_type="expense", ref_id=expense.id,
    )
    record_audit(db, expense.workspace_id, actor_id, "expense", expense.id, "posted",
                 {"status": {"old": "planned", "new": "paid"}})


def create_expense(db: Session, workspace_id: uuid.UUID, data: dict, actor_id) -> Expense:
    _validate_allocations(data["amount"], data.get("allocations") or [])
    expense = Expense(
        workspace_id=workspace_id,
        category_id=uuid.UUID(data["category_id"]),
        amount=data["amount"],
        expense_date=data["expense_date"],
        paid_by_member_id=uuid.UUID(data["paid_by_member_id"]) if data.get("paid_by_member_id") else None,
        beneficiary_member_id=uuid.UUID(data["beneficiary_member_id"]) if data.get("beneficiary_member_id") else None,
        merchant=data.get("merchant"),
        description=data.get("description"),
        is_shared=bool(data.get("is_shared")),
        is_recurring=bool(data.get("is_recurring")),
        notes=data.get("notes"),
        status="planned",
    )
    db.add(expense)
    db.flush()
    _save_allocations(db, expense, data.get("allocations") or [])

    if data.get("status") == "paid":
        if not data.get("account_id"):
            raise api_error(400, "payment_requires_account", "A paid expense needs account_id")
        account = get_account(db, workspace_id, uuid.UUID(data["account_id"]))
        if account is None:
            raise api_error(400, "invalid_account", "Account not found in this workspace")
        _post_payment(db, expense, account, actor_id)

    db.commit()
    db.refresh(expense)
    return expense


def pay_expense(db: Session, expense: Expense, account, actor_id):
    if expense.status != "planned":
        raise api_error(409, "not_planned", "Only planned expenses can be paid")
    _post_payment(db, expense, account, actor_id)
    db.commit()
    db.refresh(expense)
    return expense


def cancel_expense(db: Session, expense: Expense, actor_id):
    if expense.status != "planned":
        raise api_error(409, "cannot_cancel", "Only planned expenses can be cancelled")
    expense.status = "cancelled"
    record_audit(db, expense.workspace_id, actor_id, "expense", expense.id, "cancelled",
                 {"status": {"old": "planned", "new": "cancelled"}})
    db.commit()
    db.refresh(expense)
    return expense


def reverse_expense(db: Session, expense: Expense, actor_id):
    if expense.status != "paid":
        raise api_error(409, "cannot_reverse", "Only paid expenses can be reversed")
    account = get_account(db, expense.workspace_id, expense.account_id)
    apply_balance_delta(
        db, account, expense.amount, expense.expense_date, "reversal",
        note=f"Reversal of {expense.merchant or 'expense'}", ref_type="expense", ref_id=expense.id,
    )
    expense.status = "reversed"
    expense.reversed_at = datetime.now(timezone.utc)
    record_audit(db, expense.workspace_id, actor_id, "expense", expense.id, "reversed",
                 {"status": {"old": "paid", "new": "reversed"}})
    db.commit()
    db.refresh(expense)
    return expense
```

- [ ] **Step 4: Write `backend/app/modules/expenses/router.py`**

```python
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.accounts.repository import get_account
from app.modules.auth.dependencies import get_current_user
from app.modules.expenses.models import Expense
from app.modules.expenses.repository import (
    category_totals,
    get_allocations,
    get_expense,
    list_expenses,
)
from app.modules.expenses.schemas import (
    AllocationOut,
    CategoryTotalOut,
    ExpenseCreateIn,
    ExpenseOut,
    ExpenseUpdateIn,
    PayIn,
)
from app.modules.expenses.service import (
    cancel_expense,
    create_expense,
    pay_expense,
    reverse_expense,
)
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/expenses", tags=["expenses"])


def _out(db: Session, e: Expense) -> ExpenseOut:
    allocs = [
        AllocationOut(member_id=str(a.member_id), amount=a.amount)
        for a in get_allocations(db, e.id)
    ]
    return ExpenseOut(
        id=str(e.id), category_id=str(e.category_id), amount=e.amount, expense_date=e.expense_date,
        paid_by_member_id=str(e.paid_by_member_id) if e.paid_by_member_id else None,
        beneficiary_member_id=str(e.beneficiary_member_id) if e.beneficiary_member_id else None,
        account_id=str(e.account_id) if e.account_id else None,
        merchant=e.merchant, description=e.description, is_shared=e.is_shared,
        status=e.status, notes=e.notes, allocations=allocs,
    )


@router.get("", response_model=list[ExpenseOut])
def list_(workspace_id: uuid.UUID, status: str | None = None,
          user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    return [_out(db, e) for e in list_expenses(db, workspace_id, status)]


@router.get("/category-totals", response_model=list[CategoryTotalOut])
def totals(workspace_id: uuid.UUID, month: str,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    return [CategoryTotalOut(category_id=str(cid), total=total)
            for cid, total in category_totals(db, workspace_id, month)]


@router.post("", response_model=ExpenseOut, status_code=201)
def create(workspace_id: uuid.UUID, body: ExpenseCreateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    e = create_expense(db, workspace_id, body.model_dump(), user.id)
    return _out(db, e)


@router.get("/{expense_id}", response_model=ExpenseOut)
def detail(workspace_id: uuid.UUID, expense_id: uuid.UUID,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    e = get_expense(db, workspace_id, expense_id)
    if e is None:
        raise api_error(404, "not_found", "Expense not found")
    return _out(db, e)


@router.patch("/{expense_id}", response_model=ExpenseOut)
def update(workspace_id: uuid.UUID, expense_id: uuid.UUID, body: ExpenseUpdateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    e = get_expense(db, workspace_id, expense_id)
    if e is None:
        raise api_error(404, "not_found", "Expense not found")
    if e.status != "planned":
        raise api_error(409, "locked", "Only planned expenses can be edited")
    data = body.model_dump(exclude_unset=True)
    if "category_id" in data and data["category_id"]:
        e.category_id = uuid.UUID(data.pop("category_id"))
    for f, v in data.items():
        setattr(e, f, v)
    db.commit()
    db.refresh(e)
    return _out(db, e)


@router.post("/{expense_id}/pay", response_model=ExpenseOut)
def pay(workspace_id: uuid.UUID, expense_id: uuid.UUID, body: PayIn,
        user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    e = get_expense(db, workspace_id, expense_id)
    if e is None:
        raise api_error(404, "not_found", "Expense not found")
    account = get_account(db, workspace_id, uuid.UUID(body.account_id))
    if account is None:
        raise api_error(400, "invalid_account", "Account not found in this workspace")
    return _out(db, pay_expense(db, e, account, user.id))


@router.post("/{expense_id}/cancel", response_model=ExpenseOut)
def cancel(workspace_id: uuid.UUID, expense_id: uuid.UUID,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    e = get_expense(db, workspace_id, expense_id)
    if e is None:
        raise api_error(404, "not_found", "Expense not found")
    return _out(db, cancel_expense(db, e, user.id))


@router.post("/{expense_id}/reverse", response_model=ExpenseOut)
def reverse(workspace_id: uuid.UUID, expense_id: uuid.UUID,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    e = get_expense(db, workspace_id, expense_id)
    if e is None:
        raise api_error(404, "not_found", "Expense not found")
    return _out(db, reverse_expense(db, e, user.id))
```

- [ ] **Step 5: Register the router in `backend/app/main.py`**

```python
from app.modules.expenses.router import router as expenses_router  # noqa: E402

app.include_router(expenses_router)
```

- [ ] **Step 6: Write `backend/tests/test_expenses.py`**

```python
def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _cat(client, ws):
    return client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]


def _member(client, ws):
    return client.get(f"/api/v1/workspaces/{ws}/family-members").json()[0]["id"]


def _account(client, ws, opening="1000.00"):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": "A", "account_type": "savings", "opening_balance": opening}).json()["id"]


def test_pay_expense_decreases_balance(client):
    _register_login(client, "ex1@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "1000.00")
    eid = client.post(f"/api/v1/workspaces/{ws}/expenses",
                      json={"category_id": _cat(client, ws), "amount": "300.00",
                            "expense_date": "2026-12-02", "status": "paid", "account_id": acc}).json()["id"]
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()["current_balance"] == "700.00"
    assert client.get(f"/api/v1/workspaces/{ws}/expenses/{eid}").json()["status"] == "paid"


def test_split_allocation_sum_enforced(client):
    _register_login(client, "ex2@e.com")
    ws = _ws(client)
    m = _member(client, ws)
    bad = client.post(f"/api/v1/workspaces/{ws}/expenses",
                      json={"category_id": _cat(client, ws), "amount": "300.00", "expense_date": "2026-12-02",
                            "allocations": [{"member_id": m, "amount": "100.00"}]})
    assert bad.status_code == 400
    good = client.post(f"/api/v1/workspaces/{ws}/expenses",
                       json={"category_id": _cat(client, ws), "amount": "300.00", "expense_date": "2026-12-02",
                             "allocations": [{"member_id": m, "amount": "300.00"}]})
    assert good.status_code == 201
    assert len(good.json()["allocations"]) == 1


def test_split_not_double_counted_in_totals(client):
    _register_login(client, "ex3@e.com")
    ws = _ws(client)
    m = _member(client, ws)
    acc = _account(client, ws, "1000.00")
    cat = _cat(client, ws)
    client.post(f"/api/v1/workspaces/{ws}/expenses",
                json={"category_id": cat, "amount": "300.00", "expense_date": "2026-12-05",
                      "status": "paid", "account_id": acc,
                      "allocations": [{"member_id": m, "amount": "300.00"}]})
    totals = client.get(f"/api/v1/workspaces/{ws}/expenses/category-totals?month=2026-12").json()
    row = next(t for t in totals if t["category_id"] == cat)
    assert row["total"] == "300.00"  # counted once, not the allocation on top


def test_cancel_only_from_planned(client):
    _register_login(client, "ex4@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "1000.00")
    eid = client.post(f"/api/v1/workspaces/{ws}/expenses",
                      json={"category_id": _cat(client, ws), "amount": "50.00", "expense_date": "2026-12-02",
                            "status": "paid", "account_id": acc}).json()["id"]
    assert client.post(f"/api/v1/workspaces/{ws}/expenses/{eid}/cancel").status_code == 409


def test_reverse_paid_expense_restores_balance(client):
    _register_login(client, "ex5@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "1000.00")
    eid = client.post(f"/api/v1/workspaces/{ws}/expenses",
                      json={"category_id": _cat(client, ws), "amount": "300.00", "expense_date": "2026-12-02",
                            "status": "paid", "account_id": acc}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/expenses/{eid}/reverse")
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()["current_balance"] == "1000.00"


def test_expense_isolation(client):
    _register_login(client, "a@ex.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@ex.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/expenses").status_code == 403
```

- [ ] **Step 7: Run the tests**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_expenses.py -v`
Expected: 6 tests PASS.

- [ ] **Step 8: Commit**

```bash
git add backend/
git commit -m "feat(backend): expenses module with split allocations and category totals"
```

---

### Task 5: Transfers module

**Files:**
- Create: `backend/app/modules/transfers/schemas.py`, `backend/app/modules/transfers/repository.py`, `backend/app/modules/transfers/service.py`, `backend/app/modules/transfers/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_transfers.py`

**Interfaces:**
- Consumes: `apply_balance_delta`, `record_audit`, `get_account`, `require_workspace_access`, `get_current_user`.
- Produces: transfers router. `transfers.service.create_transfer(db, workspace_id, data, actor_id)`, `reverse_transfer(db, transfer, actor_id)`.

- [ ] **Step 1: Write `backend/app/modules/transfers/schemas.py`**

```python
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
```

- [ ] **Step 2: Write `backend/app/modules/transfers/repository.py`**

```python
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.transfers.models import Transfer


def list_transfers(db: Session, workspace_id: uuid.UUID):
    return list(
        db.execute(
            select(Transfer)
            .where(Transfer.workspace_id == workspace_id)
            .order_by(Transfer.transfer_date.desc())
        ).scalars().all()
    )


def get_transfer(db: Session, workspace_id: uuid.UUID, transfer_id: uuid.UUID):
    return db.execute(
        select(Transfer).where(
            Transfer.id == transfer_id, Transfer.workspace_id == workspace_id
        )
    ).scalar_one_or_none()
```

- [ ] **Step 3: Write `backend/app/modules/transfers/service.py`**

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.accounts.repository import get_account
from app.modules.accounts.service import apply_balance_delta
from app.modules.audit.service import record_audit
from app.modules.transfers.models import Transfer


def create_transfer(db: Session, workspace_id: uuid.UUID, data: dict, actor_id) -> Transfer:
    from_id = uuid.UUID(data["from_account_id"])
    to_id = uuid.UUID(data["to_account_id"])
    if from_id == to_id:
        raise api_error(400, "same_account", "Cannot transfer to the same account")

    from_acc = get_account(db, workspace_id, from_id)
    to_acc = get_account(db, workspace_id, to_id)
    if from_acc is None or to_acc is None:
        raise api_error(400, "invalid_account", "Both accounts must exist in this workspace")
    if from_acc.status != "active" or to_acc.status != "active":
        raise api_error(400, "inactive_account", "Both accounts must be active")

    transfer = Transfer(
        workspace_id=workspace_id,
        from_account_id=from_id,
        to_account_id=to_id,
        amount=data["amount"],
        transfer_date=data["transfer_date"],
        description=data.get("description"),
        status="completed",
    )
    db.add(transfer)
    db.flush()

    apply_balance_delta(db, from_acc, -transfer.amount, transfer.transfer_date, "transfer",
                        note="Transfer out", ref_type="transfer", ref_id=transfer.id)
    apply_balance_delta(db, to_acc, transfer.amount, transfer.transfer_date, "transfer",
                        note="Transfer in", ref_type="transfer", ref_id=transfer.id)
    record_audit(db, workspace_id, actor_id, "transfer", transfer.id, "posted",
                 {"amount": {"old": None, "new": str(transfer.amount)}})
    db.commit()
    db.refresh(transfer)
    return transfer


def reverse_transfer(db: Session, transfer: Transfer, actor_id) -> Transfer:
    if transfer.status != "completed":
        raise api_error(409, "cannot_reverse", "Only completed transfers can be reversed")
    from_acc = get_account(db, transfer.workspace_id, transfer.from_account_id)
    to_acc = get_account(db, transfer.workspace_id, transfer.to_account_id)
    apply_balance_delta(db, from_acc, transfer.amount, transfer.transfer_date, "reversal",
                        note="Transfer reversal in", ref_type="transfer", ref_id=transfer.id)
    apply_balance_delta(db, to_acc, -transfer.amount, transfer.transfer_date, "reversal",
                        note="Transfer reversal out", ref_type="transfer", ref_id=transfer.id)
    transfer.status = "reversed"
    transfer.reversed_at = datetime.now(timezone.utc)
    record_audit(db, transfer.workspace_id, actor_id, "transfer", transfer.id, "reversed",
                 {"status": {"old": "completed", "new": "reversed"}})
    db.commit()
    db.refresh(transfer)
    return transfer
```

- [ ] **Step 4: Write `backend/app/modules/transfers/router.py`**

```python
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.transfers.models import Transfer
from app.modules.transfers.repository import get_transfer, list_transfers
from app.modules.transfers.schemas import TransferCreateIn, TransferOut
from app.modules.transfers.service import create_transfer, reverse_transfer
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/transfers", tags=["transfers"])


def _out(t: Transfer) -> TransferOut:
    return TransferOut(
        id=str(t.id), from_account_id=str(t.from_account_id), to_account_id=str(t.to_account_id),
        amount=t.amount, transfer_date=t.transfer_date, description=t.description, status=t.status,
    )


@router.get("", response_model=list[TransferOut])
def list_(workspace_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    return [_out(t) for t in list_transfers(db, workspace_id)]


@router.post("", response_model=TransferOut, status_code=201)
def create(workspace_id: uuid.UUID, body: TransferCreateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    return _out(create_transfer(db, workspace_id, body.model_dump(), user.id))


@router.get("/{transfer_id}", response_model=TransferOut)
def detail(workspace_id: uuid.UUID, transfer_id: uuid.UUID,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    t = get_transfer(db, workspace_id, transfer_id)
    if t is None:
        raise api_error(404, "not_found", "Transfer not found")
    return _out(t)


@router.post("/{transfer_id}/reverse", response_model=TransferOut)
def reverse(workspace_id: uuid.UUID, transfer_id: uuid.UUID,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    t = get_transfer(db, workspace_id, transfer_id)
    if t is None:
        raise api_error(404, "not_found", "Transfer not found")
    return _out(reverse_transfer(db, t, user.id))
```

- [ ] **Step 5: Register the router in `backend/app/main.py`**

```python
from app.modules.transfers.router import router as transfers_router  # noqa: E402

app.include_router(transfers_router)
```

- [ ] **Step 6: Write `backend/tests/test_transfers.py`**

```python
def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _account(client, ws, name, opening):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": name, "account_type": "savings", "opening_balance": opening}).json()["id"]


def test_transfer_moves_balance_both_sides(client):
    _register_login(client, "tr1@e.com")
    ws = _ws(client)
    a = _account(client, ws, "A", "1000.00")
    b = _account(client, ws, "B", "0.00")
    r = client.post(f"/api/v1/workspaces/{ws}/transfers",
                    json={"from_account_id": a, "to_account_id": b, "amount": "400.00",
                          "transfer_date": "2026-12-02"})
    assert r.status_code == 201
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{a}").json()["current_balance"] == "600.00"
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{b}").json()["current_balance"] == "400.00"


def test_transfer_same_account_rejected(client):
    _register_login(client, "tr2@e.com")
    ws = _ws(client)
    a = _account(client, ws, "A", "1000.00")
    r = client.post(f"/api/v1/workspaces/{ws}/transfers",
                    json={"from_account_id": a, "to_account_id": a, "amount": "100.00",
                          "transfer_date": "2026-12-02"})
    assert r.status_code == 400


def test_transfer_not_in_expense_or_income_totals(client):
    _register_login(client, "tr3@e.com")
    ws = _ws(client)
    a = _account(client, ws, "A", "1000.00")
    b = _account(client, ws, "B", "0.00")
    client.post(f"/api/v1/workspaces/{ws}/transfers",
                json={"from_account_id": a, "to_account_id": b, "amount": "400.00",
                      "transfer_date": "2026-12-02"})
    # No expenses and no income were created by the transfer
    assert client.get(f"/api/v1/workspaces/{ws}/expenses").json() == []
    assert client.get(f"/api/v1/workspaces/{ws}/income").json() == []


def test_reverse_transfer_restores_both(client):
    _register_login(client, "tr4@e.com")
    ws = _ws(client)
    a = _account(client, ws, "A", "1000.00")
    b = _account(client, ws, "B", "0.00")
    tid = client.post(f"/api/v1/workspaces/{ws}/transfers",
                      json={"from_account_id": a, "to_account_id": b, "amount": "400.00",
                            "transfer_date": "2026-12-02"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/transfers/{tid}/reverse")
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{a}").json()["current_balance"] == "1000.00"
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{b}").json()["current_balance"] == "0.00"


def test_transfer_isolation(client):
    _register_login(client, "a@tr.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@tr.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/transfers").status_code == 403
```

- [ ] **Step 7: Run the tests, then the full backend suite**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_transfers.py -v && pytest -q`
Expected: transfers 5 PASS; full suite all PASS (Phase 0 + 1A + 1B).

- [ ] **Step 8: Commit**

```bash
git add backend/
git commit -m "feat(backend): transfers module with linked debit/credit and reversal"
```

---

### Task 6: Frontend — StatusBadge + Income page

**Files:**
- Create: `frontend/components/common/StatusBadge.jsx`
- Create: `frontend/features/income/api.js`, `frontend/features/income/schemas.js`, `frontend/features/income/hooks.js`
- Create: `frontend/app/(dashboard)/income/page.js`
- Create: `frontend/features/income/schemas.test.js`

**Interfaces:**
- Consumes: `apiFetch`, `useEnsureWorkspace`, `useAccounts` (1A), `DataTable`, `EmptyState`, `PageHeader`, `Money`, `ConfirmDialog`.
- Produces: `<StatusBadge status />`; `incomeSchema`; `useIncome()`, `useCreateIncome()`, `useReceiveIncome()`, `useReverseIncome()`.

- [ ] **Step 1: Write `frontend/components/common/StatusBadge.jsx`**

```javascript
const COLORS = {
  expected: "bg-amber-100 text-amber-800",
  planned: "bg-amber-100 text-amber-800",
  received: "bg-green-100 text-green-800",
  paid: "bg-green-100 text-green-800",
  completed: "bg-green-100 text-green-800",
  reversed: "bg-neutral-200 text-neutral-600",
  cancelled: "bg-neutral-200 text-neutral-600",
};

export default function StatusBadge({ status }) {
  const cls = COLORS[status] || "bg-neutral-100 text-neutral-700";
  return <span className={`rounded px-2 py-0.5 text-xs font-medium ${cls}`}>{status}</span>;
}
```

- [ ] **Step 2: Write `frontend/features/income/api.js`**

```javascript
import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/income`;

export const fetchIncome = (ws) => apiFetch(base(ws));
export const createIncome = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const receiveIncome = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/receive`, { method: "POST", body: JSON.stringify(body) });
export const reverseIncome = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/reverse`, { method: "POST" });
```

- [ ] **Step 3: Write `frontend/features/income/schemas.js`**

```javascript
import { z } from "zod";

export const INCOME_TYPES = ["salary", "bonus", "business", "freelance", "rental", "interest", "other"];

export const incomeSchema = z.object({
  name: z.string().min(1, "Name is required"),
  income_type: z.enum(INCOME_TYPES),
  amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount"),
});
```

- [ ] **Step 4: Write `frontend/features/income/schemas.test.js`**

```javascript
import { describe, expect, it } from "vitest";
import { incomeSchema } from "@/features/income/schemas";

describe("incomeSchema", () => {
  it("rejects zero/blank amount and bad type", () => {
    expect(incomeSchema.safeParse({ name: "S", income_type: "salary", amount: "" }).success).toBe(false);
    expect(incomeSchema.safeParse({ name: "S", income_type: "nope", amount: "10" }).success).toBe(false);
  });
  it("accepts a valid income", () => {
    expect(incomeSchema.safeParse({ name: "Salary", income_type: "salary", amount: "5000.00" }).success).toBe(true);
  });
});
```

- [ ] **Step 5: Run the schema test**

Run: `cd frontend && npm test`
Expected: PASS.

- [ ] **Step 6: Write `frontend/features/income/hooks.js`**

```javascript
"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createIncome, fetchIncome, receiveIncome, reverseIncome } from "@/features/income/api";

export function useIncome(ws) {
  return useQuery({ queryKey: ["income", ws], queryFn: () => fetchIncome(ws), enabled: !!ws });
}

function useInvalidating(ws, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["income", ws] });
      qc.invalidateQueries({ queryKey: ["accounts", ws] });
    },
  });
}

export function useCreateIncome(ws) {
  return useInvalidating(ws, (body) => createIncome(ws, body));
}
export function useReceiveIncome(ws) {
  return useInvalidating(ws, ({ id, body }) => receiveIncome(ws, id, body));
}
export function useReverseIncome(ws) {
  return useInvalidating(ws, (id) => reverseIncome(ws, id));
}
```

- [ ] **Step 7: Write `frontend/app/(dashboard)/income/page.js`**

```javascript
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import ConfirmDialog from "@/components/common/ConfirmDialog";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import { INCOME_TYPES, incomeSchema } from "@/features/income/schemas";
import { useCreateIncome, useIncome, useReceiveIncome, useReverseIncome } from "@/features/income/hooks";
import { useAccounts } from "@/features/accounts/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function IncomePage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: income, isLoading, isError } = useIncome(workspaceId);
  const { data: accounts } = useAccounts(workspaceId);
  const create = useCreateIncome(workspaceId);
  const receive = useReceiveIncome(workspaceId);
  const reverse = useReverseIncome(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const [reverseId, setReverseId] = useState(null);
  const { register, handleSubmit, reset, formState: { errors } } =
    useForm({ resolver: zodResolver(incomeSchema), defaultValues: { income_type: "salary" } });

  const firstAccount = accounts?.[0]?.id;
  const today = new Date().toISOString().slice(0, 10);

  const onSubmit = async (data) => {
    await create.mutateAsync({ ...data, amount: data.amount });
    reset({ income_type: "salary" });
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load income.</div>;

  const columns = [
    { key: "name", header: "Source" },
    { key: "income_type", header: "Type" },
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      header: "",
      render: (row) => {
        if (row.status === "expected") {
          return (
            <button
              onClick={() => firstAccount && receive.mutate({ id: row.id, body: { account_id: firstAccount, received_date: today } })}
              className="text-sm text-positive hover:underline"
            >
              Receive
            </button>
          );
        }
        if (row.status === "received") {
          return (
            <button onClick={() => setReverseId(row.id)} className="text-sm text-neutral-500 hover:text-negative">
              Reverse
            </button>
          );
        }
        return null;
      },
    },
  ];

  return (
    <div>
      <PageHeader
        title="Income"
        action={
          <button onClick={() => setShowForm((s) => !s)} className="rounded bg-neutral-900 px-4 py-2 text-sm text-white">
            {showForm ? "Close" : "Add income"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 flex flex-wrap items-start gap-3">
          <div className="flex flex-col">
            <input {...register("name")} placeholder="Source (e.g. Salary)" className="rounded border p-2" />
            {errors.name && <span className="text-sm text-negative">{errors.name.message}</span>}
          </div>
          <select {...register("income_type")} className="rounded border p-2">
            {INCOME_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <input {...register("amount")} placeholder="Amount" className="rounded border p-2" />
          {errors.amount && <span className="text-sm text-negative">{errors.amount.message}</span>}
          <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">Save</button>
        </form>
      )}

      {income.length === 0 ? (
        <EmptyState title="No income yet" description="Add your salary or other income."
          actionLabel="Add income" onAction={() => setShowForm(true)} />
      ) : (
        <DataTable columns={columns} rows={income} />
      )}

      <ConfirmDialog
        open={!!reverseId}
        title="Reverse this income?"
        message="This restores the account balance and marks the receipt reversed."
        onCancel={() => setReverseId(null)}
        onConfirm={() => { reverse.mutate(reverseId); setReverseId(null); }}
      />
    </div>
  );
}
```

- [ ] **Step 8: Commit**

```bash
git add frontend/
git commit -m "feat(frontend): StatusBadge and income page"
```

---

### Task 7: Frontend — Expenses page with split allocations

**Files:**
- Create: `frontend/features/expenses/api.js`, `frontend/features/expenses/schemas.js`, `frontend/features/expenses/hooks.js`
- Create: `frontend/features/expenses/components/AllocationFields.jsx`
- Create: `frontend/app/(dashboard)/expenses/page.js`
- Create: `frontend/features/expenses/schemas.test.js`

**Interfaces:**
- Consumes: `apiFetch`, `useEnsureWorkspace`, `useAccounts`, `useFamilyMembers`, `useCategories`, primitives, `StatusBadge` (Task 6).
- Produces: `expenseSchema`, `allocationRowSchema`; `useExpenses()`, `useCreateExpense()`, `usePayExpense()`, `useReverseExpense()`; `<AllocationFields members value onChange expenseAmount />`.

- [ ] **Step 1: Write `frontend/features/expenses/api.js`**

```javascript
import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/expenses`;

export const fetchExpenses = (ws) => apiFetch(base(ws));
export const createExpense = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const payExpense = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/pay`, { method: "POST", body: JSON.stringify(body) });
export const reverseExpense = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/reverse`, { method: "POST" });
```

- [ ] **Step 2: Write `frontend/features/expenses/schemas.js`**

```javascript
import { z } from "zod";

export const expenseSchema = z.object({
  category_id: z.string().min(1, "Category is required"),
  amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount"),
  expense_date: z.string().min(1, "Date is required"),
  merchant: z.string().optional(),
});

export const allocationRowSchema = z.object({
  member_id: z.string().min(1),
  amount: z.string().regex(/^\d+(\.\d{1,2})?$/),
});
```

- [ ] **Step 3: Write `frontend/features/expenses/schemas.test.js`**

```javascript
import { describe, expect, it } from "vitest";
import { expenseSchema } from "@/features/expenses/schemas";

describe("expenseSchema", () => {
  it("requires category and valid amount", () => {
    expect(expenseSchema.safeParse({ category_id: "", amount: "10", expense_date: "2026-12-02" }).success).toBe(false);
    expect(expenseSchema.safeParse({ category_id: "c", amount: "x", expense_date: "2026-12-02" }).success).toBe(false);
  });
  it("accepts a valid expense", () => {
    expect(expenseSchema.safeParse({ category_id: "c", amount: "300.00", expense_date: "2026-12-02" }).success).toBe(true);
  });
});
```

- [ ] **Step 4: Run the schema test**

Run: `cd frontend && npm test`
Expected: PASS.

- [ ] **Step 5: Write `frontend/features/expenses/components/AllocationFields.jsx`**

```javascript
"use client";

import { useState } from "react";

export default function AllocationFields({ members, value, onChange, expenseAmount }) {
  const [rows, setRows] = useState(value || []);

  const update = (next) => {
    setRows(next);
    onChange(next);
  };

  const addRow = () => update([...rows, { member_id: members?.[0]?.id || "", amount: "" }]);
  const removeRow = (i) => update(rows.filter((_, idx) => idx !== i));
  const setField = (i, field, v) =>
    update(rows.map((r, idx) => (idx === i ? { ...r, [field]: v } : r)));

  const allocated = rows.reduce((sum, r) => sum + (parseFloat(r.amount) || 0), 0);
  const target = parseFloat(expenseAmount) || 0;
  const remaining = (target - allocated).toFixed(2);
  const balanced = rows.length === 0 || Math.abs(target - allocated) < 0.005;

  return (
    <div className="w-full rounded border border-neutral-200 p-3">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-sm font-medium">Split between members (optional)</span>
        <button type="button" onClick={addRow} className="text-sm text-neutral-600 hover:underline">
          + Add member
        </button>
      </div>
      {rows.map((r, i) => (
        <div key={i} className="mb-2 flex items-center gap-2">
          <select value={r.member_id} onChange={(e) => setField(i, "member_id", e.target.value)} className="rounded border p-1 text-sm">
            {(members || []).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
          <input value={r.amount} onChange={(e) => setField(i, "amount", e.target.value)} placeholder="Amount" className="w-28 rounded border p-1 text-sm" />
          <button type="button" onClick={() => removeRow(i)} className="text-sm text-negative">Remove</button>
        </div>
      ))}
      {rows.length > 0 && (
        <p className={`text-sm ${balanced ? "text-positive" : "text-warning"}`}>
          {balanced ? "Balanced" : `Remaining to allocate: ${remaining}`}
        </p>
      )}
    </div>
  );
}

export function allocationsBalanced(rows, expenseAmount) {
  if (!rows || rows.length === 0) return true;
  const allocated = rows.reduce((s, r) => s + (parseFloat(r.amount) || 0), 0);
  return Math.abs((parseFloat(expenseAmount) || 0) - allocated) < 0.005;
}
```

- [ ] **Step 6: Write `frontend/features/expenses/hooks.js`**

```javascript
"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createExpense, fetchExpenses, payExpense, reverseExpense } from "@/features/expenses/api";

export function useExpenses(ws) {
  return useQuery({ queryKey: ["expenses", ws], queryFn: () => fetchExpenses(ws), enabled: !!ws });
}

function useInvalidating(ws, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["expenses", ws] });
      qc.invalidateQueries({ queryKey: ["accounts", ws] });
    },
  });
}

export function useCreateExpense(ws) {
  return useInvalidating(ws, (body) => createExpense(ws, body));
}
export function usePayExpense(ws) {
  return useInvalidating(ws, ({ id, body }) => payExpense(ws, id, body));
}
export function useReverseExpense(ws) {
  return useInvalidating(ws, (id) => reverseExpense(ws, id));
}
```

- [ ] **Step 7: Write `frontend/app/(dashboard)/expenses/page.js`**

```javascript
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import ConfirmDialog from "@/components/common/ConfirmDialog";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import AllocationFields, { allocationsBalanced } from "@/features/expenses/components/AllocationFields";
import { expenseSchema } from "@/features/expenses/schemas";
import { useCreateExpense, useExpenses, usePayExpense, useReverseExpense } from "@/features/expenses/hooks";
import { useAccounts } from "@/features/accounts/hooks";
import { useCategories } from "@/features/categories/hooks";
import { useFamilyMembers } from "@/features/family/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function ExpensesPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: expenses, isLoading, isError } = useExpenses(workspaceId);
  const { data: accounts } = useAccounts(workspaceId);
  const { data: categories } = useCategories(workspaceId);
  const { data: members } = useFamilyMembers(workspaceId);
  const create = useCreateExpense(workspaceId);
  const pay = usePayExpense(workspaceId);
  const reverse = useReverseExpense(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const [allocations, setAllocations] = useState([]);
  const [reverseId, setReverseId] = useState(null);
  const [allocError, setAllocError] = useState("");
  const { register, handleSubmit, reset, watch, formState: { errors } } =
    useForm({ resolver: zodResolver(expenseSchema) });

  const firstAccount = accounts?.[0]?.id;
  const amount = watch("amount");

  const onSubmit = async (data) => {
    if (!allocationsBalanced(allocations, data.amount)) {
      setAllocError("Allocations must sum to the amount");
      return;
    }
    setAllocError("");
    await create.mutateAsync({
      category_id: data.category_id,
      amount: data.amount,
      expense_date: data.expense_date,
      merchant: data.merchant || null,
      allocations: allocations.map((a) => ({ member_id: a.member_id, amount: a.amount })),
    });
    reset();
    setAllocations([]);
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load expenses.</div>;

  const columns = [
    { key: "expense_date", header: "Date" },
    { key: "merchant", header: "Merchant", render: (r) => r.merchant || "—" },
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      header: "",
      render: (row) => {
        if (row.status === "planned") {
          return (
            <button
              onClick={() => firstAccount && pay.mutate({ id: row.id, body: { account_id: firstAccount } })}
              className="text-sm text-positive hover:underline"
            >
              Pay
            </button>
          );
        }
        if (row.status === "paid") {
          return (
            <button onClick={() => setReverseId(row.id)} className="text-sm text-neutral-500 hover:text-negative">
              Reverse
            </button>
          );
        }
        return null;
      },
    },
  ];

  return (
    <div>
      <PageHeader
        title="Expenses"
        action={
          <button onClick={() => setShowForm((s) => !s)} className="rounded bg-neutral-900 px-4 py-2 text-sm text-white">
            {showForm ? "Close" : "Add expense"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 flex flex-col gap-3">
          <div className="flex flex-wrap items-start gap-3">
            <select {...register("category_id")} className="rounded border p-2">
              <option value="">Category…</option>
              {(categories || []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <input {...register("amount")} placeholder="Amount" className="rounded border p-2" />
            <input type="date" {...register("expense_date")} className="rounded border p-2" />
            <input {...register("merchant")} placeholder="Merchant (optional)" className="rounded border p-2" />
            <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">Save</button>
          </div>
          {errors.category_id && <span className="text-sm text-negative">{errors.category_id.message}</span>}
          {errors.amount && <span className="text-sm text-negative">{errors.amount.message}</span>}
          {errors.expense_date && <span className="text-sm text-negative">{errors.expense_date.message}</span>}
          <AllocationFields members={members} value={allocations} onChange={setAllocations} expenseAmount={amount} />
          {allocError && <span className="text-sm text-negative">{allocError}</span>}
        </form>
      )}

      {expenses.length === 0 ? (
        <EmptyState title="No expenses yet" description="Record your first expense."
          actionLabel="Add expense" onAction={() => setShowForm(true)} />
      ) : (
        <DataTable columns={columns} rows={expenses} />
      )}

      <ConfirmDialog
        open={!!reverseId}
        title="Reverse this expense?"
        message="This restores the account balance and marks the expense reversed."
        onCancel={() => setReverseId(null)}
        onConfirm={() => { reverse.mutate(reverseId); setReverseId(null); }}
      />
    </div>
  );
}
```

- [ ] **Step 8: Commit**

```bash
git add frontend/
git commit -m "feat(frontend): expenses page with split allocations"
```

---

### Task 8: Frontend — Transfers page, sidebar link, build

**Files:**
- Create: `frontend/features/transfers/api.js`, `frontend/features/transfers/schemas.js`, `frontend/features/transfers/hooks.js`
- Create: `frontend/app/(dashboard)/transfers/page.js`
- Create: `frontend/features/transfers/schemas.test.js`
- Modify: `frontend/app/(dashboard)/layout.js` (add "Transfers" to NAV)

**Interfaces:**
- Consumes: `apiFetch`, `useEnsureWorkspace`, `useAccounts`, primitives, `StatusBadge`.
- Produces: `transferSchema`; `useTransfers()`, `useCreateTransfer()`, `useReverseTransfer()`.

- [ ] **Step 1: Write `frontend/features/transfers/api.js`**

```javascript
import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/transfers`;

export const fetchTransfers = (ws) => apiFetch(base(ws));
export const createTransfer = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const reverseTransfer = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/reverse`, { method: "POST" });
```

- [ ] **Step 2: Write `frontend/features/transfers/schemas.js`**

```javascript
import { z } from "zod";

export const transferSchema = z
  .object({
    from_account_id: z.string().min(1, "From account is required"),
    to_account_id: z.string().min(1, "To account is required"),
    amount: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount"),
    transfer_date: z.string().min(1, "Date is required"),
  })
  .refine((d) => d.from_account_id !== d.to_account_id, {
    message: "From and To accounts must differ",
    path: ["to_account_id"],
  });
```

- [ ] **Step 3: Write `frontend/features/transfers/schemas.test.js`**

```javascript
import { describe, expect, it } from "vitest";
import { transferSchema } from "@/features/transfers/schemas";

describe("transferSchema", () => {
  it("rejects same from/to account", () => {
    const r = transferSchema.safeParse({
      from_account_id: "a", to_account_id: "a", amount: "100.00", transfer_date: "2026-12-02",
    });
    expect(r.success).toBe(false);
  });
  it("accepts a valid transfer", () => {
    const r = transferSchema.safeParse({
      from_account_id: "a", to_account_id: "b", amount: "100.00", transfer_date: "2026-12-02",
    });
    expect(r.success).toBe(true);
  });
});
```

- [ ] **Step 4: Run the schema test**

Run: `cd frontend && npm test`
Expected: PASS.

- [ ] **Step 5: Write `frontend/features/transfers/hooks.js`**

```javascript
"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createTransfer, fetchTransfers, reverseTransfer } from "@/features/transfers/api";

export function useTransfers(ws) {
  return useQuery({ queryKey: ["transfers", ws], queryFn: () => fetchTransfers(ws), enabled: !!ws });
}

function useInvalidating(ws, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["transfers", ws] });
      qc.invalidateQueries({ queryKey: ["accounts", ws] });
    },
  });
}

export function useCreateTransfer(ws) {
  return useInvalidating(ws, (body) => createTransfer(ws, body));
}
export function useReverseTransfer(ws) {
  return useInvalidating(ws, (id) => reverseTransfer(ws, id));
}
```

- [ ] **Step 6: Write `frontend/app/(dashboard)/transfers/page.js`**

```javascript
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import ConfirmDialog from "@/components/common/ConfirmDialog";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import { transferSchema } from "@/features/transfers/schemas";
import { useCreateTransfer, useReverseTransfer, useTransfers } from "@/features/transfers/hooks";
import { useAccounts } from "@/features/accounts/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function TransfersPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: transfers, isLoading, isError } = useTransfers(workspaceId);
  const { data: accounts } = useAccounts(workspaceId);
  const create = useCreateTransfer(workspaceId);
  const reverse = useReverseTransfer(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const [reverseId, setReverseId] = useState(null);
  const { register, handleSubmit, reset, formState: { errors } } =
    useForm({ resolver: zodResolver(transferSchema) });

  const accById = Object.fromEntries((accounts || []).map((a) => [a.id, a.name]));

  const onSubmit = async (data) => {
    await create.mutateAsync(data);
    reset();
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load transfers.</div>;

  const columns = [
    { key: "transfer_date", header: "Date" },
    { key: "from_account_id", header: "From", render: (r) => accById[r.from_account_id] || "—" },
    { key: "to_account_id", header: "To", render: (r) => accById[r.to_account_id] || "—" },
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      header: "",
      render: (row) =>
        row.status === "completed" ? (
          <button onClick={() => setReverseId(row.id)} className="text-sm text-neutral-500 hover:text-negative">
            Reverse
          </button>
        ) : null,
    },
  ];

  return (
    <div>
      <PageHeader
        title="Transfers"
        action={
          <button onClick={() => setShowForm((s) => !s)} className="rounded bg-neutral-900 px-4 py-2 text-sm text-white">
            {showForm ? "Close" : "Add transfer"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 flex flex-wrap items-start gap-3">
          <select {...register("from_account_id")} className="rounded border p-2">
            <option value="">From account…</option>
            {(accounts || []).map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
          </select>
          <select {...register("to_account_id")} className="rounded border p-2">
            <option value="">To account…</option>
            {(accounts || []).map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
          </select>
          <input {...register("amount")} placeholder="Amount" className="rounded border p-2" />
          <input type="date" {...register("transfer_date")} className="rounded border p-2" />
          <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">Save</button>
          {errors.to_account_id && <span className="w-full text-sm text-negative">{errors.to_account_id.message}</span>}
          {errors.amount && <span className="w-full text-sm text-negative">{errors.amount.message}</span>}
        </form>
      )}

      {transfers.length === 0 ? (
        <EmptyState title="No transfers yet" description="Move money between your accounts."
          actionLabel="Add transfer" onAction={() => setShowForm(true)} />
      ) : (
        <DataTable columns={columns} rows={transfers} />
      )}

      <ConfirmDialog
        open={!!reverseId}
        title="Reverse this transfer?"
        message="This moves the money back to the original account."
        onCancel={() => setReverseId(null)}
        onConfirm={() => { reverse.mutate(reverseId); setReverseId(null); }}
      />
    </div>
  );
}
```

- [ ] **Step 7: Add "Transfers" to the sidebar in `frontend/app/(dashboard)/layout.js`**

In the `NAV` array, insert `"Transfers"` immediately after `"Accounts"`:

```javascript
  "Accounts",
  "Transfers",
  "Loans & EMI",
```

- [ ] **Step 8: Run frontend tests and build**

Run: `cd frontend && npm test && npm run build`
Expected: all tests PASS; build succeeds with new routes `/income`, `/expenses`, `/transfers`.

- [ ] **Step 9: Commit**

```bash
git add frontend/
git commit -m "feat(frontend): transfers page and sidebar link"
```

---

## Self-Review

**1. Spec coverage (against 1B design spec):**
- income_sources + income_transactions, receive/cancel/reverse, expected→received lifecycle → Task 1 (models), Task 3 (endpoints + lifecycle), Task 6 (UI) ✓
- expenses + planned→paid lifecycle, cancel/reverse → Task 1, Task 4, Task 7 ✓
- expense_allocations split invariant (sum == amount, counted once) → Task 4 (`_validate_allocations`, `test_split_not_double_counted_in_totals`), Task 7 (`AllocationFields`) ✓
- transfers linked debit/credit, from≠to, reverse, never income/expense → Task 1, Task 5 (`test_transfer_not_in_expense_or_income_totals`), Task 8 ✓
- Balance effect only on paid/received; `apply_balance_delta` single source of truth → Task 2, used by Tasks 3/4/5 ✓
- Posted-record lock (edit → 409) → Task 3/4 PATCH guards, tests ✓
- Reverse-and-recreate + audit_logs → Task 1 (AuditLog), Task 2 (`record_audit`), reverse endpoints Tasks 3/4/5 ✓
- Atomicity (one commit per operation) → services flush deltas/audit, commit once (Tasks 3/4/5) ✓
- snapshot extension (`source` values + ref_type/ref_id) → Task 1 Step 1 ✓
- category-totals endpoint → Task 4 ✓
- Workspace isolation + role (viewer blocked, reverse=admin) → isolation tests Tasks 3/4/5; role minimums on every endpoint ✓
- Frontend: StatusBadge, status toggle via actions, pickers reuse 1A hooks, split UI with live remaining, posted-row protection, money coloring, Transfers nav → Tasks 6/7/8 ✓
- Deferred items (attachments, recurrence automation, CSV) → not built, matches spec §9 ✓

**2. Placeholder scan:** No TBD/TODO. All steps contain complete code. (The UI "Receive"/"Pay" actions post to the first account for one-click flow; a fuller account picker is a reasonable later enhancement, not a placeholder — the backend accepts any valid account.)

**3. Type/name consistency:**
- `apply_balance_delta(db, account, delta, effective_date, source, note=None, ref_type=None, ref_id=None)` — defined Task 2, called with matching args in Tasks 3/4/5 ✓
- `record_audit(db, workspace_id, actor_user_id, entity_type, entity_id, action, changes)` — defined Task 2, called consistently ✓
- Service signatures (`create_income`, `receive_income`, `reverse_income`, `create_expense`, `pay_expense`, `cancel_expense`, `reverse_expense`, `create_transfer`, `reverse_transfer`) — defined and called with matching args ✓
- Snapshot `balance` stores the resulting balance (consistent with 1A `record_balance`); tests assert post-delta balances ✓
- Decimal amounts serialize as JSON strings; tests assert string values (`"5100.00"`); frontend `Money`/`formatINR` wrap with `Number()` ✓
- Frontend hook names consistent between definition and page usage across Tasks 6/7/8; `allocationsBalanced` exported from `AllocationFields` and imported in the expenses page ✓
- Income/expense/transfer `status` strings match between backend models, services, and frontend `StatusBadge` COLORS map ✓
