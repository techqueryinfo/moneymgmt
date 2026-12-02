# Phase 1C — Budgets, Cash-Flow Report & Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete Phase 1 with budgets (live utilization), a basic cash-flow report, and the real monthly dashboard (summary cards, income/expense + category charts, safe-to-spend, recent activity).

**Architecture:** Follows the established domain-module pattern. A new pure `shared/periods.py::period_bounds` helper centralizes month/quarter/year math and is reused by budgets, reports, dashboard, and the refactored 1B `category_totals`. Budgets store only limits; actual spending and all report/dashboard figures are computed live from 1B records (traceable, no stored actuals).

**Tech Stack:** Backend — FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, pytest. Frontend — Next.js App Router, React (JS/JSX), TanStack Query, React Hook Form, Zod, Recharts, Vitest + RTL.

## Global Constraints

- **NO TypeScript.** Frontend `.js`/`.jsx` only.
- Money columns `NUMERIC(18,2)`; all arithmetic uses Python `Decimal`.
- Every workspace-owned table carries `id` (UUID), `workspace_id`, `created_at`, `updated_at`, and `status` where relevant.
- Never trust `workspace_id` from the body — read it from the path after `require_workspace_access(workspace_id, user, db, min_role=...)`. Reads `viewer`; budget writes `member`; archive `admin`.
- Every reported number is traceable to underlying records; budgets store limits only, actuals are computed live.
- A budget limit is never treated as an expense. Transfers never count as income or expense.
- Safe-to-spend is simplified and labeled `excludes_planned_savings`; missing data returns `insufficient_data` rather than a misleading number.
- Default currency `INR`.

## Phase 0/1A/1B interfaces this plan consumes (already exist)

- `app.core.database.Base`, `get_db`; `app.core.exceptions.api_error`.
- `app.core.permissions.require_workspace_access(workspace_id, user, db, *, min_role="viewer")`.
- `app.modules.auth.dependencies.get_current_user`.
- `app.modules.expenses.models.Expense` (`status`, `expense_date`, `category_id`, `amount`).
- `app.modules.income.models.IncomeTransaction` (`status`, `received_date`, `expected_date`, `income_type`, `amount`).
- `app.modules.accounts.models.Account` (`status`, `current_balance`).
- `app.modules.income.repository.list_income`, `app.modules.expenses.repository.list_expenses`, `app.modules.transfers.repository.list_transfers`.
- `app.modules.expenses.repository.category_totals(db, workspace_id, month)` — to be refactored in Task 1.
- Frontend: `apiFetch`; `useEnsureWorkspace`; primitives `DataTable`, `PageHeader`, `EmptyState`, `Money`, `StatusBadge`, `ConfirmDialog`.

---

### Task 1: Shared period_bounds helper + aggregation repository functions

**Files:**
- Create: `backend/app/shared/periods.py`
- Modify: `backend/app/modules/expenses/repository.py`
- Create: `backend/app/modules/income/queries.py`
- Create: `backend/app/modules/accounts/queries.py`
- Create: `backend/tests/test_periods.py`
- Create: `backend/tests/test_aggregations.py`

**Interfaces:**
- Produces: `shared.periods.period_bounds(period_type: str, anchor: date) -> tuple[date, date]` returning `(start, end_exclusive)` for `month|quarter|year`; raises `ValueError` for other types.
- Produces: `expenses.repository.paid_totals_by_category(db, workspace_id, start, end) -> list[(category_id, Decimal)]`; `expenses.repository.paid_total(db, workspace_id, start, end) -> Decimal`; `expenses.repository.planned_committed_total(db, workspace_id, from_date) -> Decimal` (sum of planned expenses with `expense_date >= from_date`).
- Produces: `income.queries.received_total(db, workspace_id, start, end) -> Decimal`; `income.queries.received_by_type(db, workspace_id, start, end) -> list[(income_type, Decimal)]`; `income.queries.upcoming_expected_total(db, workspace_id, from_date, to_date) -> Decimal`.
- Produces: `accounts.queries.active_balance_total(db, workspace_id) -> Decimal`.
- `expenses.repository.category_totals(db, workspace_id, month)` keeps its signature but delegates to `period_bounds` + `paid_totals_by_category`.

- [ ] **Step 1: Write the failing test `backend/tests/test_periods.py`**

```python
from datetime import date

import pytest

from app.shared.periods import period_bounds


def test_month_bounds():
    assert period_bounds("month", date(2026, 12, 15)) == (date(2026, 12, 1), date(2027, 1, 1))
    assert period_bounds("month", date(2026, 2, 3)) == (date(2026, 2, 1), date(2026, 3, 1))


def test_quarter_bounds():
    assert period_bounds("quarter", date(2026, 2, 10)) == (date(2026, 1, 1), date(2026, 4, 1))
    assert period_bounds("quarter", date(2026, 12, 31)) == (date(2026, 10, 1), date(2027, 1, 1))


def test_year_bounds():
    assert period_bounds("year", date(2026, 7, 1)) == (date(2026, 1, 1), date(2027, 1, 1))


def test_invalid_period():
    with pytest.raises(ValueError):
        period_bounds("weekly", date(2026, 1, 1))
```

- [ ] **Step 2: Run it to verify it fails**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_periods.py -v`
Expected: FAIL (module not found).

- [ ] **Step 3: Write `backend/app/shared/periods.py`**

```python
from datetime import date


def period_bounds(period_type: str, anchor: date) -> tuple[date, date]:
    """Return (start, end_exclusive) for the period containing anchor."""
    if period_type == "month":
        start = date(anchor.year, anchor.month, 1)
        if anchor.month == 12:
            end = date(anchor.year + 1, 1, 1)
        else:
            end = date(anchor.year, anchor.month + 1, 1)
    elif period_type == "quarter":
        q_index = (anchor.month - 1) // 3
        start_month = q_index * 3 + 1
        start = date(anchor.year, start_month, 1)
        end_month = start_month + 3
        if end_month > 12:
            end = date(anchor.year + 1, end_month - 12, 1)
        else:
            end = date(anchor.year, end_month, 1)
    elif period_type == "year":
        start = date(anchor.year, 1, 1)
        end = date(anchor.year + 1, 1, 1)
    else:
        raise ValueError(f"Unknown period_type: {period_type}")
    return start, end
```

- [ ] **Step 4: Run it to verify it passes**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_periods.py -v`
Expected: PASS (4 tests).

- [ ] **Step 5: Refactor `backend/app/modules/expenses/repository.py`**

Replace the `category_totals` function (and add the new helpers) so the whole file reads:

```python
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.expenses.models import Expense, ExpenseAllocation
from app.shared.periods import period_bounds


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


def paid_totals_by_category(db: Session, workspace_id: uuid.UUID, start: date, end: date):
    return db.execute(
        select(Expense.category_id, func.coalesce(func.sum(Expense.amount), 0))
        .where(
            Expense.workspace_id == workspace_id,
            Expense.status == "paid",
            Expense.expense_date >= start,
            Expense.expense_date < end,
        )
        .group_by(Expense.category_id)
    ).all()


def paid_total(db: Session, workspace_id: uuid.UUID, start: date, end: date) -> Decimal:
    return db.execute(
        select(func.coalesce(func.sum(Expense.amount), 0)).where(
            Expense.workspace_id == workspace_id,
            Expense.status == "paid",
            Expense.expense_date >= start,
            Expense.expense_date < end,
        )
    ).scalar_one()


def planned_committed_total(db: Session, workspace_id: uuid.UUID, from_date: date) -> Decimal:
    return db.execute(
        select(func.coalesce(func.sum(Expense.amount), 0)).where(
            Expense.workspace_id == workspace_id,
            Expense.status == "planned",
            Expense.expense_date >= from_date,
        )
    ).scalar_one()


def category_totals(db: Session, workspace_id: uuid.UUID, month: str):
    """month is 'YYYY-MM'. Totals paid expenses in that month by category."""
    start, end = period_bounds("month", date.fromisoformat(f"{month}-01"))
    return paid_totals_by_category(db, workspace_id, start, end)
```

- [ ] **Step 6: Write `backend/app/modules/income/queries.py`**

```python
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.income.models import IncomeTransaction


def received_total(db: Session, workspace_id: uuid.UUID, start: date, end: date) -> Decimal:
    return db.execute(
        select(func.coalesce(func.sum(IncomeTransaction.amount), 0)).where(
            IncomeTransaction.workspace_id == workspace_id,
            IncomeTransaction.status == "received",
            IncomeTransaction.received_date >= start,
            IncomeTransaction.received_date < end,
        )
    ).scalar_one()


def received_by_type(db: Session, workspace_id: uuid.UUID, start: date, end: date):
    return db.execute(
        select(IncomeTransaction.income_type, func.coalesce(func.sum(IncomeTransaction.amount), 0))
        .where(
            IncomeTransaction.workspace_id == workspace_id,
            IncomeTransaction.status == "received",
            IncomeTransaction.received_date >= start,
            IncomeTransaction.received_date < end,
        )
        .group_by(IncomeTransaction.income_type)
    ).all()


def upcoming_expected_total(db: Session, workspace_id: uuid.UUID, from_date: date, to_date: date) -> Decimal:
    return db.execute(
        select(func.coalesce(func.sum(IncomeTransaction.amount), 0)).where(
            IncomeTransaction.workspace_id == workspace_id,
            IncomeTransaction.status == "expected",
            IncomeTransaction.expected_date >= from_date,
            IncomeTransaction.expected_date <= to_date,
        )
    ).scalar_one()
```

- [ ] **Step 7: Write `backend/app/modules/accounts/queries.py`**

```python
import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.accounts.models import Account


def active_balance_total(db: Session, workspace_id: uuid.UUID) -> Decimal:
    return db.execute(
        select(func.coalesce(func.sum(Account.current_balance), 0)).where(
            Account.workspace_id == workspace_id,
            Account.status == "active",
        )
    ).scalar_one()


def active_count(db: Session, workspace_id: uuid.UUID) -> int:
    return db.execute(
        select(func.count(Account.id)).where(
            Account.workspace_id == workspace_id, Account.status == "active"
        )
    ).scalar_one()
```

- [ ] **Step 8: Write `backend/tests/test_aggregations.py`**

```python
def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_category_totals_still_works_after_refactor(client):
    _register_login(client, "agg@e.com")
    ws = _ws(client)
    cat = client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]
    acc = client.post(f"/api/v1/workspaces/{ws}/accounts",
                      json={"name": "A", "account_type": "savings", "opening_balance": "1000.00"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/expenses",
                json={"category_id": cat, "amount": "120.00", "expense_date": "2026-12-10",
                      "status": "paid", "account_id": acc})
    totals = client.get(f"/api/v1/workspaces/{ws}/expenses/category-totals?month=2026-12").json()
    assert any(t["category_id"] == cat and t["total"] == "120.00" for t in totals)
```

- [ ] **Step 9: Run the tests**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_periods.py tests/test_aggregations.py tests/test_expenses.py -v`
Expected: all PASS (period helper, refactored category-totals, and existing expense tests still green).

- [ ] **Step 10: Commit**

```bash
git add backend/app/shared/periods.py backend/app/modules/expenses/repository.py \
        backend/app/modules/income/queries.py backend/app/modules/accounts/queries.py \
        backend/tests/test_periods.py backend/tests/test_aggregations.py
git commit -m "feat(backend): shared period_bounds helper and aggregation queries"
```

---

### Task 2: Budgets models and migration

**Files:**
- Create: `backend/app/modules/budgets/__init__.py`, `backend/app/modules/budgets/models.py`
- Modify: `backend/app/models.py`
- Create: `backend/tests/test_budget_models.py`

**Interfaces:**
- Produces: `budgets.models.Budget` (`id`, `workspace_id`, `name`, `period_type`, `period_start`, `overall_limit` nullable, `carry_forward` bool, `alert_thresholds` JSONB, `status`, timestamps) and `BudgetCategory` (`id`, `workspace_id`, `budget_id`, `category_id`, `limit_amount`, timestamps).

- [ ] **Step 1: Create `backend/app/modules/budgets/__init__.py`** (empty) and **`backend/app/modules/budgets/models.py`**

```python
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (
        UniqueConstraint("workspace_id", "period_type", "period_start", name="uq_budget_period"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    period_type: Mapped[str] = mapped_column(String(16), nullable=False)  # month|quarter|year
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    overall_limit: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    carry_forward: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    alert_thresholds: Mapped[list] = mapped_column(JSONB, default=lambda: [70, 90, 100], nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class BudgetCategory(Base):
    __tablename__ = "budget_categories"
    __table_args__ = (
        UniqueConstraint("budget_id", "category_id", name="uq_budget_category"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False
    )
    budget_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("budgets.id"), index=True, nullable=False
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("expense_categories.id"), nullable=False
    )
    limit_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

- [ ] **Step 2: Register models in `backend/app/models.py`**

Add these imports alongside the others:

```python
from app.modules.budgets.models import Budget, BudgetCategory  # noqa: F401
```

- [ ] **Step 3: Write `backend/tests/test_budget_models.py`**

```python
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
```

- [ ] **Step 4: Generate and apply the migration**

Run: `cd backend && source .venv/bin/activate && alembic revision --autogenerate -m "phase1c budgets" && alembic upgrade head`
Expected: new tables `budgets`, `budget_categories`.

- [ ] **Step 5: Run the model test**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_budget_models.py -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/app/modules/budgets/ backend/app/models.py \
        backend/migrations/versions/*phase1c*.py backend/tests/test_budget_models.py
git commit -m "feat(backend): budgets models and migration"
```

---

### Task 3: Budgets endpoints with live utilization

**Files:**
- Create: `backend/app/modules/budgets/schemas.py`, `backend/app/modules/budgets/repository.py`, `backend/app/modules/budgets/service.py`, `backend/app/modules/budgets/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_budgets.py`

**Interfaces:**
- Consumes: `period_bounds`; `expenses.repository.paid_totals_by_category`, `paid_total`; `require_workspace_access`, `get_current_user`.
- Produces: `budgets.service.compute_budget(db, budget) -> dict` returning `{"overall": line, "categories": [line, ...]}` where each `line` is `{category_id?, limit, actual, remaining, percent_used, status}` with `status` in `within|near|over`.
- Produces: budgets router (list/create/detail-with-utilization/patch/archive).

- [ ] **Step 1: Write `backend/app/modules/budgets/schemas.py`**

```python
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class BudgetCategoryIn(BaseModel):
    category_id: str
    limit_amount: Decimal = Field(gt=0)


class BudgetCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    period_type: str = Field(pattern="^(month|quarter|year)$")
    period_start: date
    overall_limit: Decimal | None = Field(default=None, gt=0)
    carry_forward: bool = False
    alert_thresholds: list[int] = Field(default_factory=lambda: [70, 90, 100])
    categories: list[BudgetCategoryIn] = Field(default_factory=list)


class BudgetUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    overall_limit: Decimal | None = Field(default=None, gt=0)
    carry_forward: bool | None = None
    alert_thresholds: list[int] | None = None
    categories: list[BudgetCategoryIn] | None = None


class BudgetLineOut(BaseModel):
    category_id: str | None
    limit: Decimal | None
    actual: Decimal
    remaining: Decimal | None
    percent_used: float
    status: str


class BudgetOut(BaseModel):
    id: str
    name: str
    period_type: str
    period_start: date
    overall_limit: Decimal | None
    carry_forward: bool
    alert_thresholds: list[int]
    status: str
    overall: BudgetLineOut
    categories: list[BudgetLineOut]
```

- [ ] **Step 2: Write `backend/app/modules/budgets/repository.py`**

```python
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.budgets.models import Budget, BudgetCategory


def list_budgets(db: Session, workspace_id: uuid.UUID, status: str | None = None):
    stmt = select(Budget).where(Budget.workspace_id == workspace_id)
    if status:
        stmt = stmt.where(Budget.status == status)
    return list(db.execute(stmt.order_by(Budget.period_start.desc())).scalars().all())


def get_budget(db: Session, workspace_id: uuid.UUID, budget_id: uuid.UUID):
    return db.execute(
        select(Budget).where(Budget.id == budget_id, Budget.workspace_id == workspace_id)
    ).scalar_one_or_none()


def get_lines(db: Session, budget_id: uuid.UUID):
    return list(
        db.execute(
            select(BudgetCategory).where(BudgetCategory.budget_id == budget_id)
        ).scalars().all()
    )


def category_in_budget(db: Session, budget_id: uuid.UUID, category_id: uuid.UUID) -> bool:
    return db.execute(
        select(BudgetCategory).where(
            BudgetCategory.budget_id == budget_id, BudgetCategory.category_id == category_id
        )
    ).scalar_one_or_none() is not None
```

- [ ] **Step 3: Write `backend/app/modules/budgets/service.py`**

```python
import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.budgets.models import Budget, BudgetCategory
from app.modules.budgets.repository import get_lines
from app.modules.expenses.repository import paid_total, paid_totals_by_category
from app.shared.periods import period_bounds


def _status(percent: float, thresholds: list[int]) -> str:
    near = max([t for t in thresholds if t < 100], default=90)
    if percent >= 100:
        return "over"
    if percent >= near:
        return "near"
    return "within"


def _line(limit, actual: Decimal, thresholds: list[int], category_id=None) -> dict:
    if limit is None:
        return {"category_id": category_id, "limit": None, "actual": actual,
                "remaining": None, "percent_used": 0.0, "status": "within"}
    pct = float(round((actual / limit * 100), 1)) if limit and limit > 0 else 0.0
    return {"category_id": category_id, "limit": limit, "actual": actual,
            "remaining": limit - actual, "percent_used": pct,
            "status": _status(pct, thresholds)}


def compute_budget(db: Session, budget: Budget) -> dict:
    start, end = period_bounds(budget.period_type, budget.period_start)
    thresholds = budget.alert_thresholds or [70, 90, 100]

    totals = {str(cid): amount for cid, amount in paid_totals_by_category(db, budget.workspace_id, start, end)}
    overall_actual = paid_total(db, budget.workspace_id, start, end)

    categories = []
    for line in get_lines(db, budget.id):
        actual = Decimal(str(totals.get(str(line.category_id), 0)))
        categories.append(_line(line.limit_amount, actual, thresholds, str(line.category_id)))

    overall = _line(budget.overall_limit, Decimal(str(overall_actual)), thresholds, None)
    return {"overall": overall, "categories": categories}


def create_budget(db: Session, workspace_id: uuid.UUID, data: dict) -> Budget:
    existing = db.query(Budget).filter_by(
        workspace_id=workspace_id, period_type=data["period_type"], period_start=data["period_start"]
    ).first()
    if existing is not None:
        raise api_error(409, "budget_exists", "A budget for this period already exists")
    budget = Budget(
        workspace_id=workspace_id,
        name=data["name"],
        period_type=data["period_type"],
        period_start=data["period_start"],
        overall_limit=data.get("overall_limit"),
        carry_forward=bool(data.get("carry_forward")),
        alert_thresholds=data.get("alert_thresholds") or [70, 90, 100],
    )
    db.add(budget)
    db.flush()
    _replace_lines(db, budget, data.get("categories") or [])
    db.commit()
    db.refresh(budget)
    return budget


def _replace_lines(db: Session, budget: Budget, categories: list[dict]):
    db.query(BudgetCategory).filter_by(budget_id=budget.id).delete()
    seen = set()
    for c in categories:
        cid = c["category_id"]
        if cid in seen:
            raise api_error(400, "duplicate_category", "Each category can appear once per budget")
        seen.add(cid)
        db.add(BudgetCategory(
            workspace_id=budget.workspace_id, budget_id=budget.id,
            category_id=uuid.UUID(cid), limit_amount=Decimal(str(c["limit_amount"])),
        ))
    db.flush()


def update_budget(db: Session, budget: Budget, data: dict) -> Budget:
    for field in ("name", "overall_limit", "carry_forward", "alert_thresholds"):
        if field in data and data[field] is not None:
            setattr(budget, field, data[field])
    if data.get("categories") is not None:
        _replace_lines(db, budget, data["categories"])
    db.commit()
    db.refresh(budget)
    return budget
```

- [ ] **Step 4: Write `backend/app/modules/budgets/router.py`**

```python
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.budgets.models import Budget
from app.modules.budgets.repository import get_budget, list_budgets
from app.modules.budgets.schemas import (
    BudgetCreateIn,
    BudgetLineOut,
    BudgetOut,
    BudgetUpdateIn,
)
from app.modules.budgets.service import compute_budget, create_budget, update_budget
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/budgets", tags=["budgets"])


def _out(db: Session, b: Budget) -> BudgetOut:
    comp = compute_budget(db, b)
    return BudgetOut(
        id=str(b.id), name=b.name, period_type=b.period_type, period_start=b.period_start,
        overall_limit=b.overall_limit, carry_forward=b.carry_forward,
        alert_thresholds=b.alert_thresholds, status=b.status,
        overall=BudgetLineOut(**comp["overall"]),
        categories=[BudgetLineOut(**line) for line in comp["categories"]],
    )


@router.get("", response_model=list[BudgetOut])
def list_(workspace_id: uuid.UUID, status: str | None = None,
          user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    return [_out(db, b) for b in list_budgets(db, workspace_id, status)]


@router.post("", response_model=BudgetOut, status_code=201)
def create(workspace_id: uuid.UUID, body: BudgetCreateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    b = create_budget(db, workspace_id, body.model_dump())
    return _out(db, b)


@router.get("/{budget_id}", response_model=BudgetOut)
def detail(workspace_id: uuid.UUID, budget_id: uuid.UUID,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    b = get_budget(db, workspace_id, budget_id)
    if b is None:
        raise api_error(404, "not_found", "Budget not found")
    return _out(db, b)


@router.patch("/{budget_id}", response_model=BudgetOut)
def update(workspace_id: uuid.UUID, budget_id: uuid.UUID, body: BudgetUpdateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    b = get_budget(db, workspace_id, budget_id)
    if b is None:
        raise api_error(404, "not_found", "Budget not found")
    return _out(db, update_budget(db, b, body.model_dump(exclude_unset=True)))


@router.post("/{budget_id}/archive", response_model=BudgetOut)
def archive(workspace_id: uuid.UUID, budget_id: uuid.UUID,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    b = get_budget(db, workspace_id, budget_id)
    if b is None:
        raise api_error(404, "not_found", "Budget not found")
    b.status = "archived"
    db.commit()
    db.refresh(b)
    return _out(db, b)
```

- [ ] **Step 5: Register the router in `backend/app/main.py`**

```python
from app.modules.budgets.router import router as budgets_router  # noqa: E402

app.include_router(budgets_router)
```

- [ ] **Step 6: Write `backend/tests/test_budgets.py`**

```python
def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _cat(client, ws):
    return client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]


def _account(client, ws):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": "A", "account_type": "savings", "opening_balance": "100000.00"}).json()["id"]


def _pay(client, ws, cat, acc, amount, day="2026-12-10"):
    client.post(f"/api/v1/workspaces/{ws}/expenses",
                json={"category_id": cat, "amount": amount, "expense_date": day,
                      "status": "paid", "account_id": acc})


def test_budget_utilization_statuses(client):
    _register_login(client, "b1@e.com")
    ws = _ws(client)
    cat = _cat(client, ws)
    acc = _account(client, ws)
    bid = client.post(f"/api/v1/workspaces/{ws}/budgets",
                      json={"name": "Dec", "period_type": "month", "period_start": "2026-12-01",
                            "categories": [{"category_id": cat, "limit_amount": "5000.00"}]}).json()["id"]
    _pay(client, ws, cat, acc, "2000.00")
    line = client.get(f"/api/v1/workspaces/{ws}/budgets/{bid}").json()["categories"][0]
    assert line["actual"] == "2000.00"
    assert line["remaining"] == "3000.00"
    assert line["percent_used"] == 40.0
    assert line["status"] == "within"
    _pay(client, ws, cat, acc, "2800.00")  # total 4800 -> 96%
    assert client.get(f"/api/v1/workspaces/{ws}/budgets/{bid}").json()["categories"][0]["status"] == "near"
    _pay(client, ws, cat, acc, "700.00")  # total 5500 -> 110%
    assert client.get(f"/api/v1/workspaces/{ws}/budgets/{bid}").json()["categories"][0]["status"] == "over"


def test_out_of_period_expense_excluded(client):
    _register_login(client, "b2@e.com")
    ws = _ws(client)
    cat = _cat(client, ws)
    acc = _account(client, ws)
    bid = client.post(f"/api/v1/workspaces/{ws}/budgets",
                      json={"name": "Dec", "period_type": "month", "period_start": "2026-12-01",
                            "categories": [{"category_id": cat, "limit_amount": "5000.00"}]}).json()["id"]
    _pay(client, ws, cat, acc, "1000.00", day="2026-11-30")
    assert client.get(f"/api/v1/workspaces/{ws}/budgets/{bid}").json()["categories"][0]["actual"] == "0.00"


def test_duplicate_period_rejected(client):
    _register_login(client, "b3@e.com")
    ws = _ws(client)
    body = {"name": "Dec", "period_type": "month", "period_start": "2026-12-01"}
    assert client.post(f"/api/v1/workspaces/{ws}/budgets", json=body).status_code == 201
    assert client.post(f"/api/v1/workspaces/{ws}/budgets", json=body).status_code == 409


def test_budget_isolation(client):
    _register_login(client, "a@bud.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@bud.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/budgets").status_code == 403
```

- [ ] **Step 7: Run the tests**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_budgets.py -v`
Expected: 4 tests PASS.

- [ ] **Step 8: Commit**

```bash
git add backend/app/modules/budgets/ backend/app/main.py backend/tests/test_budgets.py
git commit -m "feat(backend): budgets endpoints with live utilization"
```

---

### Task 4: Reports module (cash-flow)

**Files:**
- Create: `backend/app/modules/reports/__init__.py`, `backend/app/modules/reports/schemas.py`, `backend/app/modules/reports/service.py`, `backend/app/modules/reports/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_reports.py`

**Interfaces:**
- Consumes: `period_bounds`; `income.queries.received_total`, `received_by_type`; `expenses.repository.paid_total`, `paid_totals_by_category`.
- Produces: `reports.service.cash_flow(db, workspace_id, period_type, anchor) -> dict`.

- [ ] **Step 1: Write `backend/app/modules/reports/__init__.py`** (empty) and **`backend/app/modules/reports/schemas.py`**

```python
from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class CategoryTotal(BaseModel):
    category_id: str
    total: Decimal


class IncomeTypeTotal(BaseModel):
    income_type: str
    total: Decimal


class CashFlowOut(BaseModel):
    period_start: date
    period_end: date
    income_received: Decimal
    expenses_paid: Decimal
    net: Decimal
    by_category: list[CategoryTotal]
    income_by_type: list[IncomeTypeTotal]
```

- [ ] **Step 2: Write `backend/app/modules/reports/service.py`**

```python
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.modules.expenses.repository import paid_total, paid_totals_by_category
from app.modules.income.queries import received_by_type, received_total
from app.shared.periods import period_bounds


def cash_flow(db: Session, workspace_id: uuid.UUID, period_type: str, anchor: date) -> dict:
    start, end = period_bounds(period_type, anchor)
    income = Decimal(str(received_total(db, workspace_id, start, end)))
    expenses = Decimal(str(paid_total(db, workspace_id, start, end)))
    return {
        "period_start": start,
        "period_end": end,
        "income_received": income,
        "expenses_paid": expenses,
        "net": income - expenses,
        "by_category": [
            {"category_id": str(cid), "total": Decimal(str(amt))}
            for cid, amt in paid_totals_by_category(db, workspace_id, start, end)
        ],
        "income_by_type": [
            {"income_type": t, "total": Decimal(str(amt))}
            for t, amt in received_by_type(db, workspace_id, start, end)
        ],
    }
```

- [ ] **Step 3: Write `backend/app/modules/reports/router.py`**

```python
import uuid
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.reports.schemas import CashFlowOut
from app.modules.reports.service import cash_flow
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/reports", tags=["reports"])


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
```

- [ ] **Step 4: Register the router in `backend/app/main.py`**

```python
from app.modules.reports.router import router as reports_router  # noqa: E402

app.include_router(reports_router)
```

- [ ] **Step 5: Write `backend/tests/test_reports.py`**

```python
def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_cash_flow_net_and_transfer_excluded(client):
    _register_login(client, "cf@e.com")
    ws = _ws(client)
    cat = client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]
    a = client.post(f"/api/v1/workspaces/{ws}/accounts",
                    json={"name": "A", "account_type": "savings", "opening_balance": "0.00"}).json()["id"]
    b = client.post(f"/api/v1/workspaces/{ws}/accounts",
                    json={"name": "B", "account_type": "savings", "opening_balance": "0.00"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/income",
                json={"name": "Salary", "income_type": "salary", "amount": "5000.00",
                      "status": "received", "account_id": a, "received_date": "2026-12-05"})
    client.post(f"/api/v1/workspaces/{ws}/expenses",
                json={"category_id": cat, "amount": "1200.00", "expense_date": "2026-12-06",
                      "status": "paid", "account_id": a})
    client.post(f"/api/v1/workspaces/{ws}/transfers",
                json={"from_account_id": a, "to_account_id": b, "amount": "1000.00",
                      "transfer_date": "2026-12-07"})
    r = client.get(f"/api/v1/workspaces/{ws}/reports/cash-flow?period_type=month&anchor=2026-12-15").json()
    assert r["income_received"] == "5000.00"
    assert r["expenses_paid"] == "1200.00"
    assert r["net"] == "3800.00"  # transfer not counted


def test_reports_isolation(client):
    _register_login(client, "a@cf.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@cf.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/reports/cash-flow").status_code == 403
```

- [ ] **Step 6: Run the tests**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_reports.py -v`
Expected: 2 tests PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/app/modules/reports/ backend/app/main.py backend/tests/test_reports.py
git commit -m "feat(backend): cash-flow report"
```

---

### Task 5: Dashboard module (summary + safe-to-spend)

**Files:**
- Create: `backend/app/modules/dashboard/__init__.py`, `backend/app/modules/dashboard/schemas.py`, `backend/app/modules/dashboard/service.py`, `backend/app/modules/dashboard/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_dashboard.py`

**Interfaces:**
- Consumes: `period_bounds`; `accounts.queries.active_balance_total`, `active_count`; `income.queries.received_total`, `upcoming_expected_total`; `expenses.repository.paid_total`, `paid_totals_by_category`, `planned_committed_total`; `income.repository.list_income`, `expenses.repository.list_expenses`, `transfers.repository.list_transfers`.
- Produces: `dashboard.service.safe_to_spend(db, workspace_id, reserve) -> dict`; `dashboard.service.summary(db, workspace_id, month, reserve) -> dict`.

- [ ] **Step 1: Write `backend/app/modules/dashboard/__init__.py`** (empty) and **`backend/app/modules/dashboard/schemas.py`**

```python
from decimal import Decimal

from pydantic import BaseModel


class SafeToSpendOut(BaseModel):
    available_cash: Decimal
    upcoming_income: Decimal
    committed_out: Decimal
    reserve: Decimal
    safe_to_spend: Decimal
    excludes_planned_savings: bool
    insufficient_data: bool


class CategoryTotal(BaseModel):
    category_id: str
    total: Decimal


class RecentItem(BaseModel):
    kind: str
    id: str
    label: str
    amount: Decimal
    date: str
    status: str


class SummaryOut(BaseModel):
    month: str
    income_received: Decimal
    expenses_paid: Decimal
    net: Decimal
    balances_total: Decimal
    safe_to_spend: SafeToSpendOut
    expense_by_category: list[CategoryTotal]
    budget_overall_percent: float | None
    recent: list[RecentItem]
```

- [ ] **Step 2: Write `backend/app/modules/dashboard/service.py`**

```python
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.modules.accounts.queries import active_balance_total, active_count
from app.modules.budgets.models import Budget
from app.modules.budgets.service import compute_budget
from app.modules.expenses.repository import (
    list_expenses,
    paid_total,
    paid_totals_by_category,
    planned_committed_total,
)
from app.modules.income.queries import received_total, upcoming_expected_total
from app.modules.income.repository import list_income
from app.modules.transfers.repository import list_transfers
from app.shared.periods import period_bounds


def safe_to_spend(db: Session, workspace_id: uuid.UUID, reserve: Decimal) -> dict:
    today = date.today()
    month_end = period_bounds("month", today)[1]
    cash = Decimal(str(active_balance_total(db, workspace_id)))
    upcoming = Decimal(str(upcoming_expected_total(db, workspace_id, today, month_end)))
    committed = Decimal(str(planned_committed_total(db, workspace_id, today)))
    reserve = Decimal(str(reserve or 0))
    return {
        "available_cash": cash,
        "upcoming_income": upcoming,
        "committed_out": committed,
        "reserve": reserve,
        "safe_to_spend": cash + upcoming - committed - reserve,
        "excludes_planned_savings": True,
        "insufficient_data": active_count(db, workspace_id) == 0,
    }


def _recent(db: Session, workspace_id: uuid.UUID, limit: int = 10) -> list[dict]:
    items = []
    for i in list_income(db, workspace_id)[:limit]:
        items.append({"kind": "income", "id": str(i.id), "label": i.name,
                      "amount": i.amount, "date": i.created_at, "status": i.status})
    for e in list_expenses(db, workspace_id)[:limit]:
        items.append({"kind": "expense", "id": str(e.id), "label": e.merchant or "Expense",
                      "amount": e.amount, "date": e.created_at, "status": e.status})
    for t in list_transfers(db, workspace_id)[:limit]:
        items.append({"kind": "transfer", "id": str(t.id), "label": "Transfer",
                      "amount": t.amount, "date": t.created_at, "status": t.status})
    items.sort(key=lambda x: x["date"], reverse=True)
    return [
        {"kind": it["kind"], "id": it["id"], "label": it["label"],
         "amount": it["amount"], "date": it["date"].date().isoformat(), "status": it["status"]}
        for it in items[:limit]
    ]


def summary(db: Session, workspace_id: uuid.UUID, month: str, reserve: Decimal) -> dict:
    start, end = period_bounds("month", date.fromisoformat(f"{month}-01"))
    income = Decimal(str(received_total(db, workspace_id, start, end)))
    expenses = Decimal(str(paid_total(db, workspace_id, start, end)))

    budget = db.query(Budget).filter_by(
        workspace_id=workspace_id, period_type="month", period_start=start, status="active"
    ).first()
    budget_pct = compute_budget(db, budget)["overall"]["percent_used"] if budget else None

    return {
        "month": month,
        "income_received": income,
        "expenses_paid": expenses,
        "net": income - expenses,
        "balances_total": Decimal(str(active_balance_total(db, workspace_id))),
        "safe_to_spend": safe_to_spend(db, workspace_id, reserve),
        "expense_by_category": [
            {"category_id": str(cid), "total": Decimal(str(amt))}
            for cid, amt in paid_totals_by_category(db, workspace_id, start, end)
        ],
        "budget_overall_percent": budget_pct,
        "recent": _recent(db, workspace_id),
    }
```

- [ ] **Step 3: Write `backend/app/modules/dashboard/router.py`**

```python
import uuid
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.dashboard.schemas import SummaryOut
from app.modules.dashboard.service import summary
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=SummaryOut)
def dashboard_summary(
    workspace_id: uuid.UUID,
    month: str | None = None,
    reserve: Decimal = Decimal("0"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    if month is None:
        month = date.today().strftime("%Y-%m")
    return summary(db, workspace_id, month, reserve)
```

- [ ] **Step 4: Register the router in `backend/app/main.py`**

```python
from app.modules.dashboard.router import router as dashboard_router  # noqa: E402

app.include_router(dashboard_router)
```

- [ ] **Step 5: Write `backend/tests/test_dashboard.py`**

```python
def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_safe_to_spend_components(client):
    _register_login(client, "d1@e.com")
    ws = _ws(client)
    cat = client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]
    acc = client.post(f"/api/v1/workspaces/{ws}/accounts",
                      json={"name": "A", "account_type": "savings", "opening_balance": "10000.00"}).json()["id"]
    # planned (unpaid) expense dated today or later reduces safe-to-spend
    from datetime import date
    today = date.today().isoformat()
    client.post(f"/api/v1/workspaces/{ws}/expenses",
                json={"category_id": cat, "amount": "2000.00", "expense_date": today, "status": "planned"})
    s = client.get(f"/api/v1/workspaces/{ws}/dashboard/summary?reserve=500").json()["safe_to_spend"]
    assert s["available_cash"] == "10000.00"
    assert s["committed_out"] == "2000.00"
    assert s["reserve"] == "500.00"
    assert s["safe_to_spend"] == "7500.00"  # 10000 + 0 - 2000 - 500
    assert s["excludes_planned_savings"] is True
    assert s["insufficient_data"] is False


def test_insufficient_data_without_accounts(client):
    _register_login(client, "d2@e.com")
    ws = _ws(client)
    s = client.get(f"/api/v1/workspaces/{ws}/dashboard/summary").json()["safe_to_spend"]
    assert s["insufficient_data"] is True


def test_summary_month_scoped_and_recent(client):
    _register_login(client, "d3@e.com")
    ws = _ws(client)
    cat = client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]
    acc = client.post(f"/api/v1/workspaces/{ws}/accounts",
                      json={"name": "A", "account_type": "savings", "opening_balance": "0.00"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/income",
                json={"name": "Salary", "income_type": "salary", "amount": "5000.00",
                      "status": "received", "account_id": acc, "received_date": "2026-12-05"})
    body = client.get(f"/api/v1/workspaces/{ws}/dashboard/summary?month=2026-12").json()
    assert body["income_received"] == "5000.00"
    assert any(r["kind"] == "income" for r in body["recent"])


def test_dashboard_isolation(client):
    _register_login(client, "a@dash.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@dash.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/dashboard/summary").status_code == 403
```

- [ ] **Step 6: Run the tests, then the full backend suite**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_dashboard.py -v && pytest -q`
Expected: dashboard 4 PASS; full suite all PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/app/modules/dashboard/ backend/app/main.py backend/tests/test_dashboard.py
git commit -m "feat(backend): dashboard summary and safe-to-spend"
```

---

### Task 6: Frontend — Budgets page

**Files:**
- Create: `frontend/features/budgets/api.js`, `frontend/features/budgets/schemas.js`, `frontend/features/budgets/hooks.js`
- Create: `frontend/features/budgets/components/UtilizationBar.jsx`, `frontend/features/budgets/components/BudgetCategoryFields.jsx`
- Create: `frontend/app/(dashboard)/budgets/page.js`
- Create: `frontend/features/budgets/schemas.test.js`

**Interfaces:**
- Consumes: `apiFetch`, `useEnsureWorkspace`, `useCategories` (1A), primitives, `Money`.
- Produces: `budgetSchema`; `useBudgets()`, `useCreateBudget()`; `<UtilizationBar line />`, `<BudgetCategoryFields categories value onChange />`.

- [ ] **Step 1: Write `frontend/features/budgets/api.js`**

```javascript
import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/budgets`;

export const fetchBudgets = (ws) => apiFetch(base(ws));
export const createBudget = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const archiveBudget = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/archive`, { method: "POST" });
```

- [ ] **Step 2: Write `frontend/features/budgets/schemas.js`**

```javascript
import { z } from "zod";

export const budgetSchema = z.object({
  name: z.string().min(1, "Name is required"),
  period_type: z.enum(["month", "quarter", "year"]),
  period_start: z.string().min(1, "Start date is required"),
  overall_limit: z
    .string()
    .regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount")
    .optional()
    .or(z.literal("")),
});
```

- [ ] **Step 3: Write `frontend/features/budgets/schemas.test.js`**

```javascript
import { describe, expect, it } from "vitest";
import { budgetSchema } from "@/features/budgets/schemas";

describe("budgetSchema", () => {
  it("requires name and period", () => {
    expect(budgetSchema.safeParse({ name: "", period_type: "month", period_start: "2026-12-01" }).success).toBe(false);
  });
  it("accepts a valid budget", () => {
    expect(budgetSchema.safeParse({ name: "Dec", period_type: "month", period_start: "2026-12-01" }).success).toBe(true);
  });
});
```

- [ ] **Step 4: Run the schema test**

Run: `cd frontend && npm test`
Expected: PASS.

- [ ] **Step 5: Write `frontend/features/budgets/components/UtilizationBar.jsx`**

```javascript
const BAR = { within: "bg-positive", near: "bg-warning", over: "bg-negative" };

export default function UtilizationBar({ line }) {
  const pct = Math.min(line.percent_used || 0, 100);
  return (
    <div>
      <div className="h-2 w-full overflow-hidden rounded bg-neutral-200">
        <div className={`h-2 ${BAR[line.status] || "bg-neutral-400"}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-neutral-500">{line.percent_used}% used</span>
    </div>
  );
}
```

- [ ] **Step 6: Write `frontend/features/budgets/components/BudgetCategoryFields.jsx`**

```javascript
"use client";

import { useState } from "react";

export default function BudgetCategoryFields({ categories, value, onChange }) {
  const [rows, setRows] = useState(value || []);
  const update = (next) => { setRows(next); onChange(next); };
  const addRow = () => update([...rows, { category_id: categories?.[0]?.id || "", limit_amount: "" }]);
  const removeRow = (i) => update(rows.filter((_, idx) => idx !== i));
  const setField = (i, f, v) => update(rows.map((r, idx) => (idx === i ? { ...r, [f]: v } : r)));

  return (
    <div className="w-full rounded border border-neutral-200 p-3">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-sm font-medium">Category limits (optional)</span>
        <button type="button" onClick={addRow} className="text-sm text-neutral-600 hover:underline">+ Add category</button>
      </div>
      {rows.map((r, i) => (
        <div key={i} className="mb-2 flex items-center gap-2">
          <select value={r.category_id} onChange={(e) => setField(i, "category_id", e.target.value)} className="rounded border p-1 text-sm">
            {(categories || []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <input value={r.limit_amount} onChange={(e) => setField(i, "limit_amount", e.target.value)} placeholder="Limit" className="w-28 rounded border p-1 text-sm" />
          <button type="button" onClick={() => removeRow(i)} className="text-sm text-negative">Remove</button>
        </div>
      ))}
    </div>
  );
}
```

- [ ] **Step 7: Write `frontend/features/budgets/hooks.js`**

```javascript
"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { archiveBudget, createBudget, fetchBudgets } from "@/features/budgets/api";

export function useBudgets(ws) {
  return useQuery({ queryKey: ["budgets", ws], queryFn: () => fetchBudgets(ws), enabled: !!ws });
}

function useInvalidating(ws, fn) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["budgets", ws] }),
  });
}

export function useCreateBudget(ws) {
  return useInvalidating(ws, (body) => createBudget(ws, body));
}
export function useArchiveBudget(ws) {
  return useInvalidating(ws, (id) => archiveBudget(ws, id));
}
```

- [ ] **Step 8: Write `frontend/app/(dashboard)/budgets/page.js`**

```javascript
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import EmptyState from "@/components/common/EmptyState";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import BudgetCategoryFields from "@/features/budgets/components/BudgetCategoryFields";
import UtilizationBar from "@/features/budgets/components/UtilizationBar";
import { budgetSchema } from "@/features/budgets/schemas";
import { useBudgets, useCreateBudget } from "@/features/budgets/hooks";
import { useCategories } from "@/features/categories/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function BudgetsPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: budgets, isLoading, isError } = useBudgets(workspaceId);
  const { data: categories } = useCategories(workspaceId);
  const create = useCreateBudget(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const [lines, setLines] = useState([]);
  const catName = Object.fromEntries((categories || []).map((c) => [c.id, c.name]));
  const { register, handleSubmit, reset, formState: { errors } } =
    useForm({ resolver: zodResolver(budgetSchema), defaultValues: { period_type: "month" } });

  const onSubmit = async (data) => {
    await create.mutateAsync({
      name: data.name,
      period_type: data.period_type,
      period_start: data.period_start,
      overall_limit: data.overall_limit || null,
      categories: lines.filter((l) => l.category_id && l.limit_amount),
    });
    reset({ period_type: "month" });
    setLines([]);
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load budgets.</div>;

  return (
    <div>
      <PageHeader
        title="Budgets"
        action={
          <button onClick={() => setShowForm((s) => !s)} className="rounded bg-neutral-900 px-4 py-2 text-sm text-white">
            {showForm ? "Close" : "Add budget"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 flex flex-col gap-3">
          <div className="flex flex-wrap items-start gap-3">
            <input {...register("name")} placeholder="Name (e.g. December 2026)" className="rounded border p-2" />
            <select {...register("period_type")} className="rounded border p-2">
              <option value="month">month</option>
              <option value="quarter">quarter</option>
              <option value="year">year</option>
            </select>
            <input type="date" {...register("period_start")} className="rounded border p-2" />
            <input {...register("overall_limit")} placeholder="Overall limit (optional)" className="rounded border p-2" />
            <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">Save</button>
          </div>
          {errors.name && <span className="text-sm text-negative">{errors.name.message}</span>}
          {errors.period_start && <span className="text-sm text-negative">{errors.period_start.message}</span>}
          <BudgetCategoryFields categories={categories} value={lines} onChange={setLines} />
        </form>
      )}

      {budgets.length === 0 ? (
        <EmptyState title="No budgets yet" description="Set monthly limits to track spending."
          actionLabel="Add budget" onAction={() => setShowForm(true)} />
      ) : (
        <div className="flex flex-col gap-6">
          {budgets.map((b) => (
            <div key={b.id} className="rounded border bg-white p-4">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-semibold">{b.name}</h2>
                <span className="text-sm text-neutral-500">{b.period_type}</span>
              </div>
              {b.overall_limit && (
                <div className="mb-4">
                  <div className="mb-1 flex justify-between text-sm">
                    <span>Overall</span>
                    <span><Money value={b.overall.actual} /> / <Money value={b.overall_limit} /></span>
                  </div>
                  <UtilizationBar line={b.overall} />
                </div>
              )}
              {b.categories.map((line) => (
                <div key={line.category_id} className="mb-3">
                  <div className="mb-1 flex justify-between text-sm">
                    <span>{catName[line.category_id] || "Category"}</span>
                    <span><Money value={line.actual} /> / <Money value={line.limit} /></span>
                  </div>
                  <UtilizationBar line={line} />
                </div>
              ))}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 9: Commit**

```bash
git add frontend/features/budgets/ "frontend/app/(dashboard)/budgets/"
git commit -m "feat(frontend): budgets page with utilization bars"
```

---

### Task 7: Frontend — Charts, summary cards, and the real dashboard

**Files:**
- Create: `frontend/components/charts/IncomeExpenseChart.jsx`, `frontend/components/charts/CategoryPieChart.jsx`
- Create: `frontend/components/common/SummaryCard.jsx`, `frontend/components/common/MonthSelector.jsx`
- Create: `frontend/features/dashboard/api.js`, `frontend/features/dashboard/hooks.js`
- Modify: `frontend/app/(dashboard)/dashboard/page.js`
- Create: `frontend/components/common/SummaryCard.test.jsx`

**Interfaces:**
- Consumes: `apiFetch`, `useEnsureWorkspace`, `Money`, `StatusBadge`, `useCategories`; `recharts`.
- Produces: `useDashboard(ws, month, reserve)`; `<SummaryCard title value/>`, `<MonthSelector month onChange/>`, chart components.

- [ ] **Step 1: Write `frontend/components/common/SummaryCard.jsx`**

```javascript
import Money from "@/components/common/Money";

export default function SummaryCard({ title, value, money = true, children }) {
  return (
    <div className="rounded border bg-white p-4">
      <p className="text-sm text-neutral-500">{title}</p>
      <p className="mt-1 text-xl font-semibold">{money ? <Money value={value} /> : value}</p>
      {children}
    </div>
  );
}
```

- [ ] **Step 2: Write `frontend/components/common/SummaryCard.test.jsx`**

```javascript
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import SummaryCard from "@/components/common/SummaryCard";

describe("SummaryCard", () => {
  it("renders a money value with Indian grouping", () => {
    render(<SummaryCard title="Income" value={125000} />);
    expect(screen.getByText(/1,25,000/)).toBeInTheDocument();
  });
});
```

- [ ] **Step 3: Run the test**

Run: `cd frontend && npm test`
Expected: PASS.

- [ ] **Step 4: Write `frontend/components/common/MonthSelector.jsx`**

```javascript
"use client";

function shift(month, delta) {
  const [y, m] = month.split("-").map(Number);
  const d = new Date(y, m - 1 + delta, 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

export default function MonthSelector({ month, onChange }) {
  return (
    <div className="flex items-center gap-3">
      <button onClick={() => onChange(shift(month, -1))} className="rounded border px-2 py-1 text-sm">←</button>
      <span className="text-sm font-medium">{month}</span>
      <button onClick={() => onChange(shift(month, 1))} className="rounded border px-2 py-1 text-sm">→</button>
    </div>
  );
}
```

- [ ] **Step 5: Write `frontend/components/charts/IncomeExpenseChart.jsx`**

```javascript
"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function IncomeExpenseChart({ income, expenses }) {
  const data = [
    { name: "Income", amount: Number(income || 0) },
    { name: "Expenses", amount: Number(expenses || 0) },
  ];
  return (
    <div className="h-64 w-full rounded border bg-white p-4">
      <p className="mb-2 text-sm font-medium">Income vs Expenses</p>
      <ResponsiveContainer width="100%" height="85%">
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="name" />
          <YAxis />
          <Tooltip />
          <Bar dataKey="amount" fill="#16a34a" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
```

- [ ] **Step 6: Write `frontend/components/charts/CategoryPieChart.jsx`**

```javascript
"use client";

import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

const COLORS = ["#16a34a", "#d97706", "#dc2626", "#2563eb", "#7c3aed", "#0891b2", "#ca8a04"];

export default function CategoryPieChart({ data, nameFor }) {
  const chart = (data || []).map((d) => ({ name: nameFor(d.category_id), value: Number(d.total) }));
  return (
    <div className="h-64 w-full rounded border bg-white p-4">
      <p className="mb-2 text-sm font-medium">Expense Breakdown</p>
      {chart.length === 0 ? (
        <p className="text-sm text-neutral-500">No expenses this month.</p>
      ) : (
        <ResponsiveContainer width="100%" height="85%">
          <PieChart>
            <Pie data={chart} dataKey="value" nameKey="name" outerRadius={80} label>
              {chart.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
            </Pie>
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
```

- [ ] **Step 7: Write `frontend/features/dashboard/api.js`**

```javascript
import { apiFetch } from "@/lib/api-client";

export const fetchSummary = (ws, month, reserve) =>
  apiFetch(`/api/v1/workspaces/${ws}/dashboard/summary?month=${month}&reserve=${reserve}`);
```

- [ ] **Step 8: Write `frontend/features/dashboard/hooks.js`**

```javascript
"use client";

import { useQuery } from "@tanstack/react-query";
import { fetchSummary } from "@/features/dashboard/api";

export function useDashboard(ws, month, reserve) {
  return useQuery({
    queryKey: ["dashboard", ws, month, reserve],
    queryFn: () => fetchSummary(ws, month, reserve),
    enabled: !!ws && !!month,
  });
}
```

- [ ] **Step 9: Replace `frontend/app/(dashboard)/dashboard/page.js`**

```javascript
"use client";

import { useEffect, useState } from "react";
import CategoryPieChart from "@/components/charts/CategoryPieChart";
import IncomeExpenseChart from "@/components/charts/IncomeExpenseChart";
import DataTable from "@/components/common/DataTable";
import Money from "@/components/common/Money";
import MonthSelector from "@/components/common/MonthSelector";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import SummaryCard from "@/components/common/SummaryCard";
import { useDashboard } from "@/features/dashboard/hooks";
import { useCategories } from "@/features/categories/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

function thisMonth() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

export default function DashboardPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: categories } = useCategories(workspaceId);
  const [month, setMonth] = useState(thisMonth());
  const [reserve, setReserve] = useState("0");

  useEffect(() => {
    const saved = typeof window !== "undefined" ? window.localStorage.getItem("fmm_reserve") : null;
    if (saved) setReserve(saved);
  }, []);

  const onReserve = (v) => {
    setReserve(v);
    if (typeof window !== "undefined") window.localStorage.setItem("fmm_reserve", v);
  };

  const { data, isLoading, isError } = useDashboard(workspaceId, month, reserve || "0");
  const catName = Object.fromEntries((categories || []).map((c) => [c.id, c.name]));

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load dashboard.</div>;

  const sts = data.safe_to_spend;

  const recentCols = [
    { key: "date", header: "Date" },
    { key: "kind", header: "Kind" },
    { key: "label", header: "Detail" },
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title="Dashboard" action={<MonthSelector month={month} onChange={setMonth} />} />

      <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
        <SummaryCard title="Income" value={data.income_received} />
        <SummaryCard title="Expenses" value={data.expenses_paid} />
        <SummaryCard title="Net" value={data.net} />
        <SummaryCard title="Balances" value={data.balances_total} />
        <SummaryCard title="Safe to spend" value={sts.insufficient_data ? null : sts.safe_to_spend} money={!sts.insufficient_data}>
          {sts.insufficient_data ? (
            <p className="mt-1 text-xs text-neutral-500">Add your account balance and upcoming commitments to calculate</p>
          ) : (
            <p className="mt-1 text-xs text-neutral-500">
              cash <Money value={sts.available_cash} /> + upcoming <Money value={sts.upcoming_income} /> − committed{" "}
              <Money value={sts.committed_out} /> − reserve <Money value={sts.reserve} />. Excludes planned savings.
            </p>
          )}
        </SummaryCard>
      </div>

      <div className="flex items-center gap-2">
        <label className="text-sm text-neutral-600">Reserve:</label>
        <input value={reserve} onChange={(e) => onReserve(e.target.value)} className="w-32 rounded border p-1 text-sm" />
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <IncomeExpenseChart income={data.income_received} expenses={data.expenses_paid} />
        <CategoryPieChart data={data.expense_by_category} nameFor={(id) => catName[id] || "Category"} />
      </div>

      <div>
        <h2 className="mb-2 font-semibold">Recent activity</h2>
        {data.recent.length === 0 ? (
          <p className="text-sm text-neutral-500">No activity yet.</p>
        ) : (
          <DataTable columns={recentCols} rows={data.recent} />
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 10: Commit**

```bash
git add frontend/components/charts/ frontend/components/common/SummaryCard.jsx \
        frontend/components/common/SummaryCard.test.jsx frontend/components/common/MonthSelector.jsx \
        frontend/features/dashboard/ "frontend/app/(dashboard)/dashboard/"
git commit -m "feat(frontend): real dashboard with charts, cards, and safe-to-spend"
```

---

### Task 8: Frontend — Reports page + build

**Files:**
- Create: `frontend/features/reports/api.js`, `frontend/features/reports/hooks.js`
- Create: `frontend/app/(dashboard)/reports/page.js`

**Interfaces:**
- Consumes: `apiFetch`, `useEnsureWorkspace`, `MonthSelector`, `Money`, `DataTable`, `useCategories`.
- Produces: `useCashFlow(ws, month)`.

- [ ] **Step 1: Write `frontend/features/reports/api.js`**

```javascript
import { apiFetch } from "@/lib/api-client";

export const fetchCashFlow = (ws, anchor) =>
  apiFetch(`/api/v1/workspaces/${ws}/reports/cash-flow?period_type=month&anchor=${anchor}`);
```

- [ ] **Step 2: Write `frontend/features/reports/hooks.js`**

```javascript
"use client";

import { useQuery } from "@tanstack/react-query";
import { fetchCashFlow } from "@/features/reports/api";

export function useCashFlow(ws, anchor) {
  return useQuery({
    queryKey: ["cash-flow", ws, anchor],
    queryFn: () => fetchCashFlow(ws, anchor),
    enabled: !!ws && !!anchor,
  });
}
```

- [ ] **Step 3: Write `frontend/app/(dashboard)/reports/page.js`**

```javascript
"use client";

import { useState } from "react";
import DataTable from "@/components/common/DataTable";
import Money from "@/components/common/Money";
import MonthSelector from "@/components/common/MonthSelector";
import PageHeader from "@/components/common/PageHeader";
import SummaryCard from "@/components/common/SummaryCard";
import { useCashFlow } from "@/features/reports/hooks";
import { useCategories } from "@/features/categories/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

function thisMonth() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

export default function ReportsPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: categories } = useCategories(workspaceId);
  const [month, setMonth] = useState(thisMonth());
  const anchor = `${month}-15`;
  const { data, isLoading, isError } = useCashFlow(workspaceId, anchor);
  const catName = Object.fromEntries((categories || []).map((c) => [c.id, c.name]));

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load report.</div>;

  const cols = [
    { key: "category_id", header: "Category", render: (r) => catName[r.category_id] || "Category" },
    { key: "total", header: "Spent", render: (r) => <Money value={r.total} /> },
  ];

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title="Cash-Flow Report" action={<MonthSelector month={month} onChange={setMonth} />} />
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <SummaryCard title="Income received" value={data.income_received} />
        <SummaryCard title="Expenses paid" value={data.expenses_paid} />
        <SummaryCard title="Net" value={data.net} />
      </div>
      <div>
        <h2 className="mb-2 font-semibold">By category</h2>
        {data.by_category.length === 0 ? (
          <p className="text-sm text-neutral-500">No expenses in this period.</p>
        ) : (
          <DataTable columns={cols} rows={data.by_category} />
        )}
      </div>
      <p className="text-xs text-neutral-400">CSV export arrives in a later update.</p>
    </div>
  );
}
```

- [ ] **Step 4: Run frontend tests and build**

Run: `cd frontend && npm test && npm run build`
Expected: all tests PASS; build succeeds with new routes `/budgets`, `/reports`, and the updated `/dashboard`.

- [ ] **Step 5: Commit**

```bash
git add frontend/features/reports/ "frontend/app/(dashboard)/reports/"
git commit -m "feat(frontend): cash-flow report page"
```

---

## Self-Review

**1. Spec coverage (against 1C design spec):**
- `period_bounds` helper + category_totals refactor → Task 1 ✓
- budgets + budget_categories tables → Task 2; endpoints + live utilization (within/near/over, actual/remaining/%) → Task 3 ✓
- duplicate-period rejection, duplicate-category rejection, archive → Task 3 (`create_budget`, `_replace_lines`, archive) ✓
- cash-flow report (income/expenses/net, by-category, income-by-type, transfers excluded) → Task 4 ✓
- dashboard summary (cards, income-vs-expense, category breakdown, budget overall %, recent activity) → Task 5 ✓
- safe-to-spend (components, reserve, `excludes_planned_savings`, `insufficient_data`) → Task 5 ✓
- frontend budgets page w/ UtilizationBar + category fields → Task 6 ✓
- frontend dashboard (MonthSelector, SummaryCard, charts, safe-to-spend breakdown + insufficient-data message, recent table, localStorage reserve) → Task 7 ✓
- frontend cash-flow report page (period selector, numbers, by-category, CSV-deferred note) → Task 8 ✓
- workspace isolation + role (viewer blocked from budget create; reads viewer) → tests in Tasks 3/4/5 ✓
- traceability / no stored actuals → compute_budget + report/dashboard services read live ✓
- deferred items (CSV, savings term, carry-forward rollover, reminders) → not built, matches spec §3/§8 ✓

**2. Placeholder scan:** No TBD/TODO. All steps contain complete code. The reserve input + localStorage is a deliberate MVP choice (per spec decision), not a placeholder.

**3. Type/name consistency:**
- `period_bounds(period_type, anchor) -> (start, end)` used identically in Tasks 1/3/4/5 ✓
- `paid_totals_by_category`/`paid_total`/`planned_committed_total` (expenses), `received_total`/`received_by_type`/`upcoming_expected_total` (income.queries), `active_balance_total`/`active_count` (accounts.queries) — defined Task 1, consumed Tasks 3/4/5 with matching args ✓
- `compute_budget` returns `{"overall": line, "categories": [line]}`; `line` keys (`category_id/limit/actual/remaining/percent_used/status`) match `BudgetLineOut` fields and the frontend `UtilizationBar`/budgets page usage ✓
- dashboard `safe_to_spend` dict keys match `SafeToSpendOut` and the dashboard page's `sts.*` reads ✓
- `RecentItem` fields (`kind/id/label/amount/date/status`) match `_recent` output and the dashboard recent table columns ✓
- Decimal values serialize as JSON strings; tests assert strings (e.g. `"7500.00"`); frontend `Money`/`formatINR` wrap with `Number()` ✓
- Month format `YYYY-MM` consistent across dashboard endpoint, `thisMonth()`, and `MonthSelector.shift` ✓
