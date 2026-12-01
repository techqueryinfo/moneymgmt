# Phase 1A — Family Members, Accounts & Categories Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the three foundation modules of core money management — family members (a roster of tracked people), accounts (with manual balance snapshots), and per-workspace expense categories (seeded with defaults) — fully workspace-scoped and role-guarded, with backend and frontend.

**Architecture:** Follows the Phase 0 domain-module pattern exactly: each backend module has `models.py`, `repository.py`, `service.py`, `router.py`, `schemas.py`, `tests`. Endpoints nest the workspace in the path (`/api/v1/workspaces/{workspace_id}/...`) and call the existing `require_workspace_access` guard before any data access. The frontend adds reusable primitives plus a feature folder per module (`api.js`/`schemas.js`/`hooks.js`), with a Zustand `useActiveWorkspace` store supplying the active `workspace_id`.

**Tech Stack:** Backend — FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, pytest. Frontend — Next.js App Router, React (JS/JSX), TanStack Query, React Hook Form, Zod, Zustand, Vitest + RTL.

## Global Constraints

- **NO TypeScript.** Frontend `.js`/`.jsx` only. No `tsconfig.json`, no TS deps.
- Every workspace-owned table carries `id` (UUID), `workspace_id`, `created_at`, `updated_at`, and `status` where relevant.
- Money columns are `NUMERIC(18,2)`; use Python `Decimal` in calculations.
- Never store passwords, UPI PINs, CVVs, or full card/account numbers — only a user-typed `masked_identifier`.
- Never trust a `workspace_id` from the request body — read it from the path, after `require_workspace_access(workspace_id, user, db, min_role=...)`. Role order: `viewer < member < admin < owner`. Reads require `viewer`, writes `member`, archive/close `admin`.
- Soft-archive/close; no hard deletes.
- Migrations via Alembic; no automatic table creation.
- Default currency `INR`, timezone `Asia/Kolkata`.
- Keep routes thin: routes validate + call services; services hold business rules; repositories do DB access.

## Phase 0 interfaces this plan consumes (already exist)

- `app.core.database.Base`, `get_db` (FastAPI dependency yielding `Session`).
- `app.core.exceptions.api_error(status_code, code, message, fields=None)`.
- `app.core.permissions.require_workspace_access(workspace_id: uuid.UUID, user: User, db: Session, *, min_role="viewer") -> WorkspaceMember`.
- `app.modules.auth.dependencies.get_current_user(request, db) -> User`.
- `app.modules.users.models.User`, `app.modules.workspaces.models.Workspace`, `WorkspaceMember`.
- `app.modules.auth.service.register_user(db, email, password, full_name) -> User` — creates user + personal workspace + owner membership, commits.
- `app.modules.workspaces.service.create_workspace(db, user, name, ws_type) -> Workspace` — creates workspace + owner membership, commits.
- Frontend: `apiFetch(path, options)` in `lib/api-client.js`; `formatINR(amount)` in `lib/utils.js`; `API_BASE_URL` in `lib/constants.js`; TanStack Query provider already wraps the app.

---

### Task 1: New models and Alembic migration

**Files:**
- Create: `backend/app/modules/categories/__init__.py`, `backend/app/modules/categories/models.py`
- Create: `backend/app/modules/family/__init__.py`, `backend/app/modules/family/models.py`
- Create: `backend/app/modules/accounts/__init__.py`, `backend/app/modules/accounts/models.py`
- Modify: `backend/app/models.py`
- Create: `backend/tests/test_1a_models.py`
- Create (generated): `backend/migrations/versions/<hash>_phase1a.py`

**Interfaces:**
- Produces: `app.modules.categories.models.ExpenseCategory` (cols: `id`, `workspace_id`, `name`, `parent_id` nullable, `is_default` bool, `status`, timestamps).
- Produces: `app.modules.family.models.FamilyMember` (`id`, `workspace_id`, `user_id` nullable, `workspace_member_id` nullable, `name`, `relation`, `status`, timestamps).
- Produces: `app.modules.accounts.models.Account` (`id`, `workspace_id`, `owner_member_id` nullable, `name`, `institution` nullable, `account_type`, `currency`, `opening_balance`, `current_balance`, `masked_identifier` nullable, `is_shared`, `status`, `notes` nullable, timestamps) and `AccountBalanceSnapshot` (`id`, `workspace_id`, `account_id`, `balance`, `effective_date`, `source`, `note` nullable, `created_at`).

- [ ] **Step 1: Write `backend/app/modules/categories/models.py`**

```python
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ExpenseCategory(Base):
    __tablename__ = "expense_categories"
    __table_args__ = (
        UniqueConstraint("workspace_id", "parent_id", "name", name="uq_category_name_per_parent"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("expense_categories.id"), nullable=True
    )
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)  # active|archived
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

- [ ] **Step 2: Write `backend/app/modules/family/models.py`**

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class FamilyMember(Base):
    __tablename__ = "family_members"
    __table_args__ = (
        Index(
            "uq_one_self_per_workspace",
            "workspace_id",
            unique=True,
            postgresql_where=text("relation = 'self'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    workspace_member_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspace_members.id"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    relation: Mapped[str] = mapped_column(
        String(16), default="other", nullable=False
    )  # self|spouse|child|parent|other
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)  # active|archived
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

- [ ] **Step 3: Write `backend/app/modules/accounts/models.py`**

```python
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False
    )
    owner_member_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("family_members.id"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    institution: Mapped[str | None] = mapped_column(String(255), nullable=True)
    account_type: Mapped[str] = mapped_column(
        String(24), nullable=False
    )  # savings|salary|current|cash_wallet|fd_reference|credit_card|other
    currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    opening_balance: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0, nullable=False)
    current_balance: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0, nullable=False)
    masked_identifier: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_shared: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)  # active|closed
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AccountBalanceSnapshot(Base):
    __tablename__ = "account_balance_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("accounts.id"), index=True, nullable=False
    )
    balance: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(String(16), default="manual", nullable=False)  # manual|adjustment
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

- [ ] **Step 4: Create the three `__init__.py` files** (empty)

```bash
touch backend/app/modules/categories/__init__.py \
      backend/app/modules/family/__init__.py \
      backend/app/modules/accounts/__init__.py
```

- [ ] **Step 5: Update `backend/app/models.py`** to register the new models

```python
# Aggregates all SQLAlchemy models so Base.metadata is fully populated.
from app.modules.accounts.models import Account, AccountBalanceSnapshot  # noqa: F401
from app.modules.categories.models import ExpenseCategory  # noqa: F401
from app.modules.family.models import FamilyMember  # noqa: F401
from app.modules.users.models import User  # noqa: F401
from app.modules.workspaces.models import (  # noqa: F401
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
)
```

- [ ] **Step 6: Write `backend/tests/test_1a_models.py`**

```python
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
```

- [ ] **Step 7: Generate the migration**

Run: `cd backend && source .venv/bin/activate && alembic revision --autogenerate -m "phase1a family accounts categories"`
Expected: a new file under `migrations/versions/` adding `family_members`, `accounts`, `account_balance_snapshots`, `expense_categories` with the `uq_one_self_per_workspace` partial index and `uq_category_name_per_parent` constraint.

- [ ] **Step 8: Apply the migration and run the model test**

Run: `cd backend && source .venv/bin/activate && alembic upgrade head && pytest tests/test_1a_models.py -v`
Expected: migration applies; test PASSES.

- [ ] **Step 9: Commit**

```bash
git add backend/
git commit -m "feat(backend): Phase 1A models and migration (family, accounts, categories)"
```

---

### Task 2: Default seeding wired into workspace creation

**Files:**
- Create: `backend/app/modules/categories/service.py`
- Create: `backend/app/modules/family/service.py`
- Modify: `backend/app/modules/workspaces/service.py`
- Modify: `backend/app/modules/auth/service.py`
- Create: `backend/tests/test_1a_seeding.py`

**Interfaces:**
- Consumes: `ExpenseCategory`, `FamilyMember` (Task 1); `User`, `Workspace`, `WorkspaceMember` (Phase 0).
- Produces: `categories.service.DEFAULT_CATEGORIES` (list[str]); `categories.service.seed_default_categories(db: Session, workspace_id) -> None` (adds the defaults, no commit).
- Produces: `family.service.create_self_member(db: Session, workspace_id, user: User, workspace_member: WorkspaceMember) -> FamilyMember` (adds a `relation='self'` member linked to the user + membership, no commit).

- [ ] **Step 1: Write `backend/app/modules/categories/service.py`**

```python
import uuid

from sqlalchemy.orm import Session

from app.modules.categories.models import ExpenseCategory

DEFAULT_CATEGORIES = [
    "Grocery",
    "Food and dining",
    "Rent",
    "Electricity",
    "Water",
    "Gas",
    "Mobile and internet",
    "Fuel",
    "Transport",
    "Medical",
    "Education",
    "School fees",
    "Shopping",
    "Entertainment",
    "Travel",
    "Household maintenance",
    "Personal care",
    "Donations",
    "Other",
]


def seed_default_categories(db: Session, workspace_id: uuid.UUID) -> None:
    for name in DEFAULT_CATEGORIES:
        db.add(ExpenseCategory(workspace_id=workspace_id, name=name, is_default=True))
    db.flush()
```

- [ ] **Step 2: Write `backend/app/modules/family/service.py`**

```python
import uuid

from sqlalchemy.orm import Session

from app.modules.family.models import FamilyMember
from app.modules.users.models import User
from app.modules.workspaces.models import WorkspaceMember


def create_self_member(
    db: Session, workspace_id: uuid.UUID, user: User, workspace_member: WorkspaceMember
) -> FamilyMember:
    member = FamilyMember(
        workspace_id=workspace_id,
        user_id=user.id,
        workspace_member_id=workspace_member.id,
        name=user.full_name,
        relation="self",
    )
    db.add(member)
    db.flush()
    return member
```

- [ ] **Step 3: Update `backend/app/modules/workspaces/service.py`** to seed on create

```python
from sqlalchemy.orm import Session

from app.modules.categories.service import seed_default_categories
from app.modules.family.service import create_self_member
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace, WorkspaceMember


def create_workspace(db: Session, user: User, name: str, ws_type: str) -> Workspace:
    ws = Workspace(
        name=name, type=ws_type, owner_id=user.id, currency=user.currency, timezone=user.timezone
    )
    db.add(ws)
    db.flush()
    member = WorkspaceMember(
        workspace_id=ws.id, user_id=user.id, role="owner", member_relation="self"
    )
    db.add(member)
    db.flush()
    seed_default_categories(db, ws.id)
    create_self_member(db, ws.id, user, member)
    db.commit()
    db.refresh(ws)
    return ws
```

- [ ] **Step 4: Update `backend/app/modules/auth/service.py`** `register_user` to seed on register

Replace the body of `register_user` after the existing email-exists check with:

```python
    user = User(email=email, password_hash=hash_password(password), full_name=full_name)
    db.add(user)
    db.flush()

    ws = Workspace(name=f"{full_name}'s Personal", type="personal", owner_id=user.id)
    db.add(ws)
    db.flush()

    member = WorkspaceMember(
        workspace_id=ws.id, user_id=user.id, role="owner", member_relation="self"
    )
    db.add(member)
    db.flush()

    from app.modules.categories.service import seed_default_categories
    from app.modules.family.service import create_self_member

    seed_default_categories(db, ws.id)
    create_self_member(db, ws.id, user, member)

    db.commit()
    db.refresh(user)
    return user
```

(The two imports are inside the function to avoid import cycles at module load.)

- [ ] **Step 5: Write `backend/tests/test_1a_seeding.py`**

```python
def test_register_seeds_categories_and_self_member(client, db_session):
    from app.modules.categories.models import ExpenseCategory
    from app.modules.categories.service import DEFAULT_CATEGORIES
    from app.modules.family.models import FamilyMember
    from app.modules.workspaces.models import Workspace

    client.post(
        "/api/v1/auth/register",
        json={"email": "seed@example.com", "password": "secret123", "full_name": "Seed User"},
    )
    ws = db_session.query(Workspace).filter_by(type="personal").one()

    cats = db_session.query(ExpenseCategory).filter_by(workspace_id=ws.id).all()
    assert len(cats) == len(DEFAULT_CATEGORIES)
    assert all(c.is_default for c in cats)

    selves = db_session.query(FamilyMember).filter_by(workspace_id=ws.id, relation="self").all()
    assert len(selves) == 1
    assert selves[0].name == "Seed User"
    assert selves[0].user_id is not None
```

- [ ] **Step 6: Run seeding + existing auth tests**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_1a_seeding.py tests/test_auth.py -v`
Expected: all PASS (seeding works; Phase 0 auth tests still green).

- [ ] **Step 7: Commit**

```bash
git add backend/
git commit -m "feat(backend): seed default categories and self family member on workspace creation"
```

---

### Task 3: Categories endpoints

**Files:**
- Create: `backend/app/modules/categories/schemas.py`, `backend/app/modules/categories/repository.py`, `backend/app/modules/categories/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_categories.py`

**Interfaces:**
- Consumes: `require_workspace_access`, `get_current_user`, `get_db`, `api_error`; `ExpenseCategory` (Task 1).
- Produces: router with `GET/POST /api/v1/workspaces/{workspace_id}/categories`, `PATCH /categories/{id}`, `POST /categories/{id}/archive`.
- Produces: `categories.repository.list_categories(db, workspace_id, include_archived=False) -> list[ExpenseCategory]`.

- [ ] **Step 1: Write `backend/app/modules/categories/schemas.py`**

```python
from pydantic import BaseModel, Field


class CategoryCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    parent_id: str | None = None


class CategoryUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    parent_id: str | None = None


class CategoryOut(BaseModel):
    id: str
    name: str
    parent_id: str | None
    is_default: bool
    status: str
```

- [ ] **Step 2: Write `backend/app/modules/categories/repository.py`**

```python
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.categories.models import ExpenseCategory


def list_categories(db: Session, workspace_id: uuid.UUID, include_archived: bool = False):
    stmt = select(ExpenseCategory).where(ExpenseCategory.workspace_id == workspace_id)
    if not include_archived:
        stmt = stmt.where(ExpenseCategory.status == "active")
    return list(db.execute(stmt.order_by(ExpenseCategory.name)).scalars().all())


def get_category(db: Session, workspace_id: uuid.UUID, category_id: uuid.UUID):
    return db.execute(
        select(ExpenseCategory).where(
            ExpenseCategory.id == category_id, ExpenseCategory.workspace_id == workspace_id
        )
    ).scalar_one_or_none()


def name_exists(db: Session, workspace_id: uuid.UUID, parent_id, name: str) -> bool:
    return (
        db.execute(
            select(ExpenseCategory).where(
                ExpenseCategory.workspace_id == workspace_id,
                ExpenseCategory.parent_id == parent_id,
                ExpenseCategory.name == name,
                ExpenseCategory.status == "active",
            )
        ).scalar_one_or_none()
        is not None
    )
```

- [ ] **Step 3: Write `backend/app/modules/categories/router.py`**

```python
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.categories.models import ExpenseCategory
from app.modules.categories.repository import get_category, list_categories, name_exists
from app.modules.categories.schemas import CategoryCreateIn, CategoryOut, CategoryUpdateIn
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/categories", tags=["categories"])


def _out(c: ExpenseCategory) -> CategoryOut:
    return CategoryOut(
        id=str(c.id),
        name=c.name,
        parent_id=str(c.parent_id) if c.parent_id else None,
        is_default=c.is_default,
        status=c.status,
    )


@router.get("", response_model=list[CategoryOut])
def list_(
    workspace_id: uuid.UUID,
    include_archived: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return [_out(c) for c in list_categories(db, workspace_id, include_archived)]


@router.post("", response_model=CategoryOut, status_code=201)
def create(
    workspace_id: uuid.UUID,
    body: CategoryCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    parent_uuid = uuid.UUID(body.parent_id) if body.parent_id else None
    if parent_uuid and get_category(db, workspace_id, parent_uuid) is None:
        raise api_error(400, "invalid_parent", "Parent category not found")
    if name_exists(db, workspace_id, parent_uuid, body.name):
        raise api_error(409, "duplicate_category", "A category with this name already exists here")
    cat = ExpenseCategory(workspace_id=workspace_id, name=body.name, parent_id=parent_uuid)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return _out(cat)


@router.patch("/{category_id}", response_model=CategoryOut)
def update(
    workspace_id: uuid.UUID,
    category_id: uuid.UUID,
    body: CategoryUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    cat = get_category(db, workspace_id, category_id)
    if cat is None:
        raise api_error(404, "not_found", "Category not found")
    if body.name is not None:
        cat.name = body.name
    if body.parent_id is not None:
        cat.parent_id = uuid.UUID(body.parent_id) if body.parent_id else None
    db.commit()
    db.refresh(cat)
    return _out(cat)


@router.post("/{category_id}/archive", response_model=CategoryOut)
def archive(
    workspace_id: uuid.UUID,
    category_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    cat = get_category(db, workspace_id, category_id)
    if cat is None:
        raise api_error(404, "not_found", "Category not found")
    cat.status = "archived"
    db.commit()
    db.refresh(cat)
    return _out(cat)
```

- [ ] **Step 4: Register the router in `backend/app/main.py`**

Add alongside the existing router includes:

```python
from app.modules.categories.router import router as categories_router  # noqa: E402

app.include_router(categories_router)
```

- [ ] **Step 5: Write `backend/tests/test_categories.py`**

```python
def _register_login(client, email):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "secret123", "full_name": email.split("@")[0]},
    )
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws_id(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_list_has_seeded_defaults(client):
    _register_login(client, "cat@example.com")
    ws = _ws_id(client)
    resp = client.get(f"/api/v1/workspaces/{ws}/categories")
    assert resp.status_code == 200
    assert len(resp.json()) == 19


def test_create_subcategory_and_duplicate_rejected(client):
    _register_login(client, "cat2@example.com")
    ws = _ws_id(client)
    parent = client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]
    r1 = client.post(
        f"/api/v1/workspaces/{ws}/categories",
        json={"name": "Sub A", "parent_id": parent["id"]},
    )
    assert r1.status_code == 201
    r2 = client.post(
        f"/api/v1/workspaces/{ws}/categories",
        json={"name": "Sub A", "parent_id": parent["id"]},
    )
    assert r2.status_code == 409


def test_archive_category(client):
    _register_login(client, "cat3@example.com")
    ws = _ws_id(client)
    cid = client.post(
        f"/api/v1/workspaces/{ws}/categories", json={"name": "Temp"}
    ).json()["id"]
    r = client.post(f"/api/v1/workspaces/{ws}/categories/{cid}/archive")
    assert r.status_code == 200
    assert r.json()["status"] == "archived"
    names = [c["name"] for c in client.get(f"/api/v1/workspaces/{ws}/categories").json()]
    assert "Temp" not in names


def test_category_isolation(client):
    _register_login(client, "a@cat.com")
    a_ws = _ws_id(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@cat.com")
    resp = client.get(f"/api/v1/workspaces/{a_ws}/categories")
    assert resp.status_code == 403
```

- [ ] **Step 6: Run the tests**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_categories.py -v`
Expected: 4 tests PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/
git commit -m "feat(backend): expense categories endpoints"
```

---

### Task 4: Family members endpoints

**Files:**
- Create: `backend/app/modules/family/schemas.py`, `backend/app/modules/family/repository.py`, `backend/app/modules/family/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_family.py`

**Interfaces:**
- Consumes: `require_workspace_access`, `get_current_user`, `get_db`, `api_error`; `FamilyMember` (Task 1).
- Produces: router with `GET/POST /api/v1/workspaces/{workspace_id}/family-members`, `GET/PATCH /family-members/{id}`, `POST /family-members/{id}/archive`.

- [ ] **Step 1: Write `backend/app/modules/family/schemas.py`**

```python
from pydantic import BaseModel, Field

_RELATION = "^(self|spouse|child|parent|other)$"


class FamilyMemberCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    relation: str = Field(default="other", pattern=_RELATION)


class FamilyMemberUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    relation: str | None = Field(default=None, pattern=_RELATION)


class FamilyMemberOut(BaseModel):
    id: str
    name: str
    relation: str
    status: str
    user_id: str | None
```

- [ ] **Step 2: Write `backend/app/modules/family/repository.py`**

```python
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.family.models import FamilyMember


def list_members(db: Session, workspace_id: uuid.UUID, include_archived: bool = False):
    stmt = select(FamilyMember).where(FamilyMember.workspace_id == workspace_id)
    if not include_archived:
        stmt = stmt.where(FamilyMember.status == "active")
    return list(db.execute(stmt.order_by(FamilyMember.created_at)).scalars().all())


def get_member(db: Session, workspace_id: uuid.UUID, member_id: uuid.UUID):
    return db.execute(
        select(FamilyMember).where(
            FamilyMember.id == member_id, FamilyMember.workspace_id == workspace_id
        )
    ).scalar_one_or_none()
```

- [ ] **Step 3: Write `backend/app/modules/family/router.py`**

```python
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.family.models import FamilyMember
from app.modules.family.repository import get_member, list_members
from app.modules.family.schemas import (
    FamilyMemberCreateIn,
    FamilyMemberOut,
    FamilyMemberUpdateIn,
)
from app.modules.users.models import User

router = APIRouter(
    prefix="/api/v1/workspaces/{workspace_id}/family-members", tags=["family"]
)


def _out(m: FamilyMember) -> FamilyMemberOut:
    return FamilyMemberOut(
        id=str(m.id),
        name=m.name,
        relation=m.relation,
        status=m.status,
        user_id=str(m.user_id) if m.user_id else None,
    )


@router.get("", response_model=list[FamilyMemberOut])
def list_(
    workspace_id: uuid.UUID,
    include_archived: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return [_out(m) for m in list_members(db, workspace_id, include_archived)]


@router.post("", response_model=FamilyMemberOut, status_code=201)
def create(
    workspace_id: uuid.UUID,
    body: FamilyMemberCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    if body.relation == "self":
        raise api_error(400, "self_reserved", "The 'self' member is created automatically")
    m = FamilyMember(workspace_id=workspace_id, name=body.name, relation=body.relation)
    db.add(m)
    db.commit()
    db.refresh(m)
    return _out(m)


@router.get("/{member_id}", response_model=FamilyMemberOut)
def detail(
    workspace_id: uuid.UUID,
    member_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    m = get_member(db, workspace_id, member_id)
    if m is None:
        raise api_error(404, "not_found", "Family member not found")
    return _out(m)


@router.patch("/{member_id}", response_model=FamilyMemberOut)
def update(
    workspace_id: uuid.UUID,
    member_id: uuid.UUID,
    body: FamilyMemberUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    m = get_member(db, workspace_id, member_id)
    if m is None:
        raise api_error(404, "not_found", "Family member not found")
    if body.relation == "self" and m.relation != "self":
        raise api_error(400, "self_reserved", "Cannot change a member to 'self'")
    if body.name is not None:
        m.name = body.name
    if body.relation is not None:
        m.relation = body.relation
    db.commit()
    db.refresh(m)
    return _out(m)


@router.post("/{member_id}/archive", response_model=FamilyMemberOut)
def archive(
    workspace_id: uuid.UUID,
    member_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    m = get_member(db, workspace_id, member_id)
    if m is None:
        raise api_error(404, "not_found", "Family member not found")
    if m.relation == "self":
        raise api_error(400, "cannot_archive_self", "The 'self' member cannot be archived")
    m.status = "archived"
    db.commit()
    db.refresh(m)
    return _out(m)
```

- [ ] **Step 4: Register the router in `backend/app/main.py`**

```python
from app.modules.family.router import router as family_router  # noqa: E402

app.include_router(family_router)
```

- [ ] **Step 5: Write `backend/tests/test_family.py`**

```python
def _register_login(client, email):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "secret123", "full_name": email.split("@")[0]},
    )
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws_id(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_self_member_present_after_register(client):
    _register_login(client, "fam@example.com")
    ws = _ws_id(client)
    members = client.get(f"/api/v1/workspaces/{ws}/family-members").json()
    assert any(m["relation"] == "self" for m in members)


def test_create_and_archive_member(client):
    _register_login(client, "fam2@example.com")
    ws = _ws_id(client)
    mid = client.post(
        f"/api/v1/workspaces/{ws}/family-members",
        json={"name": "Spouse", "relation": "spouse"},
    ).json()["id"]
    r = client.post(f"/api/v1/workspaces/{ws}/family-members/{mid}/archive")
    assert r.status_code == 200
    names = [m["name"] for m in client.get(f"/api/v1/workspaces/{ws}/family-members").json()]
    assert "Spouse" not in names


def test_cannot_create_second_self(client):
    _register_login(client, "fam3@example.com")
    ws = _ws_id(client)
    r = client.post(
        f"/api/v1/workspaces/{ws}/family-members", json={"name": "X", "relation": "self"}
    )
    assert r.status_code == 400


def test_family_isolation(client):
    _register_login(client, "a@fam.com")
    a_ws = _ws_id(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@fam.com")
    r = client.get(f"/api/v1/workspaces/{a_ws}/family-members")
    assert r.status_code == 403
```

- [ ] **Step 6: Run the tests**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_family.py -v`
Expected: 4 tests PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/
git commit -m "feat(backend): family members endpoints"
```

---

### Task 5: Accounts endpoints with balance snapshots

**Files:**
- Create: `backend/app/modules/accounts/schemas.py`, `backend/app/modules/accounts/repository.py`, `backend/app/modules/accounts/service.py`, `backend/app/modules/accounts/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_accounts.py`

**Interfaces:**
- Consumes: `require_workspace_access`, `get_current_user`, `get_db`, `api_error`; `Account`, `AccountBalanceSnapshot` (Task 1).
- Produces: router with `GET/POST /api/v1/workspaces/{workspace_id}/accounts`, `GET/PATCH /accounts/{id}`, `POST /accounts/{id}/balance`, `GET /accounts/{id}/balance-history`, `POST /accounts/{id}/close`.
- Produces: `accounts.service.create_account(...) -> Account` (writes initial snapshot), `accounts.service.record_balance(...) -> AccountBalanceSnapshot` (writes snapshot + updates `current_balance` in one transaction).

- [ ] **Step 1: Write `backend/app/modules/accounts/schemas.py`**

```python
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

_TYPE = "^(savings|salary|current|cash_wallet|fd_reference|credit_card|other)$"


class AccountCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    account_type: str = Field(pattern=_TYPE)
    institution: str | None = None
    owner_member_id: str | None = None
    currency: str = "INR"
    opening_balance: Decimal = Decimal("0.00")
    masked_identifier: str | None = Field(default=None, max_length=64)
    is_shared: bool = False
    notes: str | None = None


class AccountUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    institution: str | None = None
    owner_member_id: str | None = None
    masked_identifier: str | None = Field(default=None, max_length=64)
    is_shared: bool | None = None
    notes: str | None = None


class BalanceUpdateIn(BaseModel):
    balance: Decimal
    effective_date: date
    note: str | None = None


class AccountOut(BaseModel):
    id: str
    name: str
    account_type: str
    institution: str | None
    owner_member_id: str | None
    currency: str
    opening_balance: Decimal
    current_balance: Decimal
    masked_identifier: str | None
    is_shared: bool
    status: str
    notes: str | None


class SnapshotOut(BaseModel):
    id: str
    balance: Decimal
    effective_date: date
    source: str
    note: str | None
```

- [ ] **Step 2: Write `backend/app/modules/accounts/repository.py`**

```python
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.accounts.models import Account, AccountBalanceSnapshot


def list_accounts(db: Session, workspace_id: uuid.UUID, status: str | None = None):
    stmt = select(Account).where(Account.workspace_id == workspace_id)
    if status:
        stmt = stmt.where(Account.status == status)
    return list(db.execute(stmt.order_by(Account.created_at)).scalars().all())


def get_account(db: Session, workspace_id: uuid.UUID, account_id: uuid.UUID):
    return db.execute(
        select(Account).where(
            Account.id == account_id, Account.workspace_id == workspace_id
        )
    ).scalar_one_or_none()


def list_snapshots(db: Session, account_id: uuid.UUID):
    return list(
        db.execute(
            select(AccountBalanceSnapshot)
            .where(AccountBalanceSnapshot.account_id == account_id)
            .order_by(AccountBalanceSnapshot.effective_date.desc())
        )
        .scalars()
        .all()
    )
```

- [ ] **Step 3: Write `backend/app/modules/accounts/service.py`**

```python
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.modules.accounts.models import Account, AccountBalanceSnapshot


def create_account(db: Session, workspace_id: uuid.UUID, data: dict) -> Account:
    opening = data.get("opening_balance") or Decimal("0.00")
    owner = data.get("owner_member_id")
    acc = Account(
        workspace_id=workspace_id,
        name=data["name"],
        account_type=data["account_type"],
        institution=data.get("institution"),
        owner_member_id=uuid.UUID(owner) if owner else None,
        currency=data.get("currency") or "INR",
        opening_balance=opening,
        current_balance=opening,
        masked_identifier=data.get("masked_identifier"),
        is_shared=bool(data.get("is_shared")),
        notes=data.get("notes"),
    )
    db.add(acc)
    db.flush()
    db.add(
        AccountBalanceSnapshot(
            workspace_id=workspace_id,
            account_id=acc.id,
            balance=opening,
            effective_date=date.today(),
            source="manual",
            note="Opening balance",
        )
    )
    db.commit()
    db.refresh(acc)
    return acc


def record_balance(
    db: Session, account: Account, balance: Decimal, effective_date: date, note: str | None
) -> AccountBalanceSnapshot:
    snap = AccountBalanceSnapshot(
        workspace_id=account.workspace_id,
        account_id=account.id,
        balance=balance,
        effective_date=effective_date,
        source="manual",
        note=note,
    )
    db.add(snap)
    account.current_balance = balance
    db.commit()
    db.refresh(snap)
    return snap
```

- [ ] **Step 4: Write `backend/app/modules/accounts/router.py`**

```python
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.accounts.models import Account, AccountBalanceSnapshot
from app.modules.accounts.repository import get_account, list_accounts, list_snapshots
from app.modules.accounts.schemas import (
    AccountCreateIn,
    AccountOut,
    AccountUpdateIn,
    BalanceUpdateIn,
    SnapshotOut,
)
from app.modules.accounts.service import create_account, record_balance
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/accounts", tags=["accounts"])


def _out(a: Account) -> AccountOut:
    return AccountOut(
        id=str(a.id),
        name=a.name,
        account_type=a.account_type,
        institution=a.institution,
        owner_member_id=str(a.owner_member_id) if a.owner_member_id else None,
        currency=a.currency,
        opening_balance=a.opening_balance,
        current_balance=a.current_balance,
        masked_identifier=a.masked_identifier,
        is_shared=a.is_shared,
        status=a.status,
        notes=a.notes,
    )


def _snap_out(s: AccountBalanceSnapshot) -> SnapshotOut:
    return SnapshotOut(
        id=str(s.id),
        balance=s.balance,
        effective_date=s.effective_date,
        source=s.source,
        note=s.note,
    )


@router.get("", response_model=list[AccountOut])
def list_(
    workspace_id: uuid.UUID,
    status: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return [_out(a) for a in list_accounts(db, workspace_id, status)]


@router.post("", response_model=AccountOut, status_code=201)
def create(
    workspace_id: uuid.UUID,
    body: AccountCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    acc = create_account(db, workspace_id, body.model_dump())
    return _out(acc)


@router.get("/{account_id}", response_model=AccountOut)
def detail(
    workspace_id: uuid.UUID,
    account_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    acc = get_account(db, workspace_id, account_id)
    if acc is None:
        raise api_error(404, "not_found", "Account not found")
    return _out(acc)


@router.patch("/{account_id}", response_model=AccountOut)
def update(
    workspace_id: uuid.UUID,
    account_id: uuid.UUID,
    body: AccountUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    acc = get_account(db, workspace_id, account_id)
    if acc is None:
        raise api_error(404, "not_found", "Account not found")
    data = body.model_dump(exclude_unset=True)
    if "owner_member_id" in data:
        acc.owner_member_id = uuid.UUID(data["owner_member_id"]) if data["owner_member_id"] else None
        data.pop("owner_member_id")
    for field, value in data.items():
        setattr(acc, field, value)
    db.commit()
    db.refresh(acc)
    return _out(acc)


@router.post("/{account_id}/balance", response_model=SnapshotOut, status_code=201)
def update_balance(
    workspace_id: uuid.UUID,
    account_id: uuid.UUID,
    body: BalanceUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    acc = get_account(db, workspace_id, account_id)
    if acc is None:
        raise api_error(404, "not_found", "Account not found")
    snap = record_balance(db, acc, body.balance, body.effective_date, body.note)
    return _snap_out(snap)


@router.get("/{account_id}/balance-history", response_model=list[SnapshotOut])
def balance_history(
    workspace_id: uuid.UUID,
    account_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    acc = get_account(db, workspace_id, account_id)
    if acc is None:
        raise api_error(404, "not_found", "Account not found")
    return [_snap_out(s) for s in list_snapshots(db, account_id)]


@router.post("/{account_id}/close", response_model=AccountOut)
def close(
    workspace_id: uuid.UUID,
    account_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    acc = get_account(db, workspace_id, account_id)
    if acc is None:
        raise api_error(404, "not_found", "Account not found")
    acc.status = "closed"
    db.commit()
    db.refresh(acc)
    return _out(acc)
```

- [ ] **Step 5: Register the router in `backend/app/main.py`**

```python
from app.modules.accounts.router import router as accounts_router  # noqa: E402

app.include_router(accounts_router)
```

- [ ] **Step 6: Write `backend/tests/test_accounts.py`**

```python
def _register_login(client, email):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "secret123", "full_name": email.split("@")[0]},
    )
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws_id(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_create_account_sets_current_balance_and_snapshot(client):
    _register_login(client, "acc@example.com")
    ws = _ws_id(client)
    r = client.post(
        f"/api/v1/workspaces/{ws}/accounts",
        json={"name": "Savings", "account_type": "savings", "opening_balance": "1000.00"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["current_balance"] == "1000.00"
    aid = body["id"]
    hist = client.get(f"/api/v1/workspaces/{ws}/accounts/{aid}/balance-history").json()
    assert len(hist) == 1
    assert hist[0]["balance"] == "1000.00"


def test_balance_update_adds_snapshot_and_updates_current(client):
    _register_login(client, "acc2@example.com")
    ws = _ws_id(client)
    aid = client.post(
        f"/api/v1/workspaces/{ws}/accounts",
        json={"name": "Wallet", "account_type": "cash_wallet", "opening_balance": "500.00"},
    ).json()["id"]
    r = client.post(
        f"/api/v1/workspaces/{ws}/accounts/{aid}/balance",
        json={"balance": "750.50", "effective_date": "2026-12-01", "note": "top-up"},
    )
    assert r.status_code == 201
    acc = client.get(f"/api/v1/workspaces/{ws}/accounts/{aid}").json()
    assert acc["current_balance"] == "750.50"
    hist = client.get(f"/api/v1/workspaces/{ws}/accounts/{aid}/balance-history").json()
    assert len(hist) == 2
    assert hist[0]["balance"] == "750.50"  # most recent first


def test_close_account_filter(client):
    _register_login(client, "acc3@example.com")
    ws = _ws_id(client)
    aid = client.post(
        f"/api/v1/workspaces/{ws}/accounts",
        json={"name": "Old", "account_type": "other"},
    ).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/accounts/{aid}/close")
    active = client.get(f"/api/v1/workspaces/{ws}/accounts?status=active").json()
    assert all(a["id"] != aid for a in active)


def test_account_isolation(client):
    _register_login(client, "a@acc.com")
    a_ws = _ws_id(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@acc.com")
    r = client.get(f"/api/v1/workspaces/{a_ws}/accounts")
    assert r.status_code == 403


def test_viewer_cannot_create_account(client, db_session):
    # Owner A creates a workspace; add B as a viewer directly, then B tries to write.
    import uuid as _uuid

    from app.modules.users.models import User
    from app.modules.workspaces.models import WorkspaceMember

    _register_login(client, "ownerx@acc.com")
    a_ws = _ws_id(client)
    client.post("/api/v1/auth/logout")

    _register_login(client, "viewerx@acc.com")
    viewer = db_session.query(User).filter_by(email="viewerx@acc.com").one()
    db_session.add(
        WorkspaceMember(
            workspace_id=_uuid.UUID(a_ws), user_id=viewer.id, role="viewer", member_relation="other"
        )
    )
    db_session.commit()

    r = client.post(
        f"/api/v1/workspaces/{a_ws}/accounts",
        json={"name": "X", "account_type": "savings"},
    )
    assert r.status_code == 403
```

- [ ] **Step 7: Run the tests**

Run: `cd backend && source .venv/bin/activate && pytest tests/test_accounts.py -v`
Expected: 5 tests PASS.

- [ ] **Step 8: Run the full backend suite**

Run: `cd backend && source .venv/bin/activate && pytest -v`
Expected: all PASS (Phase 0 + 1A).

- [ ] **Step 9: Commit**

```bash
git add backend/
git commit -m "feat(backend): accounts endpoints with manual balance snapshots"
```

---

### Task 6: Frontend — workspace context + shared UI primitives

**Files:**
- Create: `frontend/hooks/use-active-workspace.js`
- Create: `frontend/lib/format.js`
- Create: `frontend/components/common/Money.jsx`
- Create: `frontend/components/common/PageHeader.jsx`
- Create: `frontend/components/common/EmptyState.jsx`
- Create: `frontend/components/common/ConfirmDialog.jsx`
- Create: `frontend/components/common/DataTable.jsx`
- Create: `frontend/features/__smoke__/money.test.jsx`

**Interfaces:**
- Consumes: `formatINR` (Phase 0 `lib/utils.js`), `apiFetch` (Phase 0).
- Produces: `useActiveWorkspace()` → `{ workspaceId, setWorkspaceId }` (Zustand); `useEnsureWorkspace()` → loads `/workspaces` and sets the first as active if none chosen, returns `{ workspaceId, isLoading }`.
- Produces: `<Money value={...} />`, `<PageHeader title action />`, `<EmptyState title description actionLabel onAction />`, `<ConfirmDialog open title onConfirm onCancel />`, `<DataTable columns rows />`.

- [ ] **Step 1: Write `frontend/hooks/use-active-workspace.js`**

```javascript
"use client";

import { create } from "zustand";
import { useQuery } from "@tanstack/react-query";
import { useEffect } from "react";
import { apiFetch } from "@/lib/api-client";

const useStore = create((set) => ({
  workspaceId: null,
  setWorkspaceId: (id) => set({ workspaceId: id }),
}));

export function useActiveWorkspace() {
  const workspaceId = useStore((s) => s.workspaceId);
  const setWorkspaceId = useStore((s) => s.setWorkspaceId);
  return { workspaceId, setWorkspaceId };
}

export function useEnsureWorkspace() {
  const { workspaceId, setWorkspaceId } = useActiveWorkspace();
  const { data, isLoading } = useQuery({
    queryKey: ["workspaces"],
    queryFn: () => apiFetch("/api/v1/workspaces"),
  });

  useEffect(() => {
    if (!workspaceId && data && data.length > 0) {
      setWorkspaceId(data[0].id);
    }
  }, [workspaceId, data, setWorkspaceId]);

  return { workspaceId: workspaceId || data?.[0]?.id || null, isLoading };
}
```

- [ ] **Step 2: Write `frontend/lib/format.js`** (re-export so feature code imports from one place)

```javascript
export { formatINR } from "@/lib/utils";
```

- [ ] **Step 3: Write `frontend/components/common/Money.jsx`**

```javascript
import { formatINR } from "@/lib/format";

export default function Money({ value, className = "" }) {
  return <span className={className}>{formatINR(value)}</span>;
}
```

- [ ] **Step 4: Write `frontend/features/__smoke__/money.test.jsx`**

```javascript
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import Money from "@/components/common/Money";

describe("Money", () => {
  it("formats INR with Indian grouping", () => {
    render(<Money value={125000} />);
    // en-IN grouping: ₹1,25,000.00
    expect(screen.getByText(/1,25,000/)).toBeInTheDocument();
  });
});
```

- [ ] **Step 5: Run the Money test**

Run: `cd frontend && npm test`
Expected: existing auth-schema tests + the new Money test PASS.

- [ ] **Step 6: Write `frontend/components/common/PageHeader.jsx`**

```javascript
export default function PageHeader({ title, action = null }) {
  return (
    <div className="mb-6 flex items-center justify-between">
      <h1 className="text-2xl font-semibold">{title}</h1>
      {action}
    </div>
  );
}
```

- [ ] **Step 7: Write `frontend/components/common/EmptyState.jsx`**

```javascript
export default function EmptyState({ title, description, actionLabel, onAction }) {
  return (
    <div className="flex flex-col items-center gap-3 rounded border border-dashed border-neutral-300 bg-white p-10 text-center">
      <p className="font-medium">{title}</p>
      {description && <p className="text-sm text-neutral-500">{description}</p>}
      {actionLabel && (
        <button onClick={onAction} className="mt-2 rounded bg-neutral-900 px-4 py-2 text-sm text-white">
          {actionLabel}
        </button>
      )}
    </div>
  );
}
```

- [ ] **Step 8: Write `frontend/components/common/ConfirmDialog.jsx`**

```javascript
"use client";

export default function ConfirmDialog({ open, title, message, onConfirm, onCancel }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="w-full max-w-sm rounded bg-white p-6 shadow-lg">
        <p className="font-medium">{title}</p>
        {message && <p className="mt-2 text-sm text-neutral-600">{message}</p>}
        <div className="mt-5 flex justify-end gap-3">
          <button onClick={onCancel} className="rounded border px-4 py-2 text-sm">
            Cancel
          </button>
          <button onClick={onConfirm} className="rounded bg-negative px-4 py-2 text-sm text-white">
            Confirm
          </button>
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 9: Write `frontend/components/common/DataTable.jsx`**

```javascript
export default function DataTable({ columns, rows }) {
  return (
    <div className="overflow-x-auto rounded border bg-white">
      <table className="w-full text-sm">
        <thead className="border-b bg-neutral-50 text-left text-neutral-600">
          <tr>
            {columns.map((c) => (
              <th key={c.key} className="px-4 py-2 font-medium">
                {c.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={row.id || i} className="border-b last:border-0">
              {columns.map((c) => (
                <td key={c.key} className="px-4 py-2">
                  {c.render ? c.render(row) : row[c.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
```

- [ ] **Step 10: Commit**

```bash
git add frontend/
git commit -m "feat(frontend): workspace context store and shared UI primitives"
```

---

### Task 7: Frontend — Categories management page

**Files:**
- Create: `frontend/features/categories/api.js`, `frontend/features/categories/schemas.js`, `frontend/features/categories/hooks.js`
- Create: `frontend/app/(dashboard)/settings/categories/page.js`
- Create: `frontend/features/categories/schemas.test.js`

**Interfaces:**
- Consumes: `apiFetch`; `useEnsureWorkspace` (Task 6); `DataTable`, `PageHeader`, `EmptyState`, `ConfirmDialog` (Task 6).
- Produces: `categorySchema` (Zod); `useCategories()`, `useCreateCategory()`, `useArchiveCategory()` hooks.

- [ ] **Step 1: Write `frontend/features/categories/api.js`**

```javascript
import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/categories`;

export const fetchCategories = (ws) => apiFetch(base(ws));
export const createCategory = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const archiveCategory = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/archive`, { method: "POST" });
```

- [ ] **Step 2: Write `frontend/features/categories/schemas.js`**

```javascript
import { z } from "zod";

export const categorySchema = z.object({
  name: z.string().min(1, "Name is required").max(100),
  parent_id: z.string().optional().nullable(),
});
```

- [ ] **Step 3: Write `frontend/features/categories/schemas.test.js`**

```javascript
import { describe, expect, it } from "vitest";
import { categorySchema } from "@/features/categories/schemas";

describe("categorySchema", () => {
  it("rejects empty name", () => {
    expect(categorySchema.safeParse({ name: "" }).success).toBe(false);
  });
  it("accepts a valid name", () => {
    expect(categorySchema.safeParse({ name: "Travel" }).success).toBe(true);
  });
});
```

- [ ] **Step 4: Run the schema test**

Run: `cd frontend && npm test`
Expected: PASS.

- [ ] **Step 5: Write `frontend/features/categories/hooks.js`**

```javascript
"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { archiveCategory, createCategory, fetchCategories } from "@/features/categories/api";

export function useCategories(ws) {
  return useQuery({
    queryKey: ["categories", ws],
    queryFn: () => fetchCategories(ws),
    enabled: !!ws,
  });
}

export function useCreateCategory(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body) => createCategory(ws, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["categories", ws] }),
  });
}

export function useArchiveCategory(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id) => archiveCategory(ws, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["categories", ws] }),
  });
}
```

- [ ] **Step 6: Write `frontend/app/(dashboard)/settings/categories/page.js`**

```javascript
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import PageHeader from "@/components/common/PageHeader";
import { categorySchema } from "@/features/categories/schemas";
import {
  useArchiveCategory,
  useCategories,
  useCreateCategory,
} from "@/features/categories/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function CategoriesPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: cats, isLoading, isError } = useCategories(workspaceId);
  const create = useCreateCategory(workspaceId);
  const archive = useArchiveCategory(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({ resolver: zodResolver(categorySchema) });

  const onSubmit = async (data) => {
    await create.mutateAsync({ name: data.name });
    reset();
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load categories.</div>;

  const columns = [
    { key: "name", header: "Category" },
    {
      key: "actions",
      header: "",
      render: (row) =>
        row.status === "active" ? (
          <button
            onClick={() => archive.mutate(row.id)}
            className="text-sm text-neutral-500 hover:text-negative"
          >
            Archive
          </button>
        ) : null,
    },
  ];

  return (
    <div>
      <PageHeader
        title="Expense Categories"
        action={
          <button
            onClick={() => setShowForm((s) => !s)}
            className="rounded bg-neutral-900 px-4 py-2 text-sm text-white"
          >
            {showForm ? "Close" : "Add category"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 flex items-start gap-3">
          <div className="flex flex-col">
            <input {...register("name")} placeholder="Category name" className="rounded border p-2" />
            {errors.name && <span className="text-sm text-negative">{errors.name.message}</span>}
          </div>
          <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">
            Save
          </button>
        </form>
      )}

      {cats.length === 0 ? (
        <EmptyState
          title="No categories yet"
          description="Add your first expense category."
          actionLabel="Add category"
          onAction={() => setShowForm(true)}
        />
      ) : (
        <DataTable columns={columns} rows={cats} />
      )}
    </div>
  );
}
```

- [ ] **Step 7: Commit**

```bash
git add frontend/
git commit -m "feat(frontend): expense categories management page"
```

---

### Task 8: Frontend — Family members page

**Files:**
- Create: `frontend/features/family/api.js`, `frontend/features/family/schemas.js`, `frontend/features/family/hooks.js`
- Create: `frontend/app/(dashboard)/family/page.js`
- Create: `frontend/features/family/schemas.test.js`

**Interfaces:**
- Consumes: `apiFetch`; `useEnsureWorkspace`; `DataTable`, `PageHeader`, `EmptyState` (Task 6).
- Produces: `familyMemberSchema` (Zod); `useFamilyMembers()`, `useCreateMember()`, `useArchiveMember()` hooks.

- [ ] **Step 1: Write `frontend/features/family/api.js`**

```javascript
import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/family-members`;

export const fetchMembers = (ws) => apiFetch(base(ws));
export const createMember = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const archiveMember = (ws, id) =>
  apiFetch(`${base(ws)}/${id}/archive`, { method: "POST" });
```

- [ ] **Step 2: Write `frontend/features/family/schemas.js`**

```javascript
import { z } from "zod";

export const RELATIONS = ["spouse", "child", "parent", "other"];

export const familyMemberSchema = z.object({
  name: z.string().min(1, "Name is required").max(255),
  relation: z.enum(["spouse", "child", "parent", "other"]),
});
```

- [ ] **Step 3: Write `frontend/features/family/schemas.test.js`**

```javascript
import { describe, expect, it } from "vitest";
import { familyMemberSchema } from "@/features/family/schemas";

describe("familyMemberSchema", () => {
  it("rejects a 'self' relation (reserved)", () => {
    expect(familyMemberSchema.safeParse({ name: "X", relation: "self" }).success).toBe(false);
  });
  it("accepts spouse", () => {
    expect(familyMemberSchema.safeParse({ name: "Partner", relation: "spouse" }).success).toBe(true);
  });
});
```

- [ ] **Step 4: Run the schema test**

Run: `cd frontend && npm test`
Expected: PASS.

- [ ] **Step 5: Write `frontend/features/family/hooks.js`**

```javascript
"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { archiveMember, createMember, fetchMembers } from "@/features/family/api";

export function useFamilyMembers(ws) {
  return useQuery({
    queryKey: ["family", ws],
    queryFn: () => fetchMembers(ws),
    enabled: !!ws,
  });
}

export function useCreateMember(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body) => createMember(ws, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["family", ws] }),
  });
}

export function useArchiveMember(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id) => archiveMember(ws, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["family", ws] }),
  });
}
```

- [ ] **Step 6: Write `frontend/app/(dashboard)/family/page.js`**

```javascript
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import PageHeader from "@/components/common/PageHeader";
import {
  RELATIONS,
  familyMemberSchema,
} from "@/features/family/schemas";
import {
  useArchiveMember,
  useCreateMember,
  useFamilyMembers,
} from "@/features/family/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function FamilyPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: members, isLoading, isError } = useFamilyMembers(workspaceId);
  const create = useCreateMember(workspaceId);
  const archive = useArchiveMember(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({ resolver: zodResolver(familyMemberSchema), defaultValues: { relation: "other" } });

  const onSubmit = async (data) => {
    await create.mutateAsync(data);
    reset();
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load family members.</div>;

  const columns = [
    { key: "name", header: "Name" },
    { key: "relation", header: "Relation" },
    {
      key: "actions",
      header: "",
      render: (row) =>
        row.relation !== "self" ? (
          <button
            onClick={() => archive.mutate(row.id)}
            className="text-sm text-neutral-500 hover:text-negative"
          >
            Archive
          </button>
        ) : (
          <span className="text-xs text-neutral-400">You</span>
        ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="Family Members"
        action={
          <button
            onClick={() => setShowForm((s) => !s)}
            className="rounded bg-neutral-900 px-4 py-2 text-sm text-white"
          >
            {showForm ? "Close" : "Add member"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 flex items-start gap-3">
          <div className="flex flex-col">
            <input {...register("name")} placeholder="Full name" className="rounded border p-2" />
            {errors.name && <span className="text-sm text-negative">{errors.name.message}</span>}
          </div>
          <select {...register("relation")} className="rounded border p-2">
            {RELATIONS.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
          <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">
            Save
          </button>
        </form>
      )}

      {members.length === 0 ? (
        <EmptyState
          title="No family members yet"
          description="Add the people whose finances you track."
          actionLabel="Add member"
          onAction={() => setShowForm(true)}
        />
      ) : (
        <DataTable columns={columns} rows={members} />
      )}
    </div>
  );
}
```

- [ ] **Step 7: Commit**

```bash
git add frontend/
git commit -m "feat(frontend): family members page"
```

---

### Task 9: Frontend — Accounts page with balance update

**Files:**
- Create: `frontend/features/accounts/api.js`, `frontend/features/accounts/schemas.js`, `frontend/features/accounts/hooks.js`
- Create: `frontend/app/(dashboard)/accounts/page.js`
- Create: `frontend/features/accounts/schemas.test.js`

**Interfaces:**
- Consumes: `apiFetch`; `useEnsureWorkspace`; `DataTable`, `PageHeader`, `EmptyState`, `Money` (Task 6).
- Produces: `accountSchema`, `balanceSchema` (Zod); `useAccounts()`, `useCreateAccount()`, `useUpdateBalance()` hooks; `ACCOUNT_TYPES` list.

- [ ] **Step 1: Write `frontend/features/accounts/api.js`**

```javascript
import { apiFetch } from "@/lib/api-client";

const base = (ws) => `/api/v1/workspaces/${ws}/accounts`;

export const fetchAccounts = (ws) => apiFetch(base(ws));
export const createAccount = (ws, body) =>
  apiFetch(base(ws), { method: "POST", body: JSON.stringify(body) });
export const updateBalance = (ws, id, body) =>
  apiFetch(`${base(ws)}/${id}/balance`, { method: "POST", body: JSON.stringify(body) });
```

- [ ] **Step 2: Write `frontend/features/accounts/schemas.js`**

```javascript
import { z } from "zod";

export const ACCOUNT_TYPES = [
  "savings",
  "salary",
  "current",
  "cash_wallet",
  "fd_reference",
  "credit_card",
  "other",
];

export const accountSchema = z.object({
  name: z.string().min(1, "Name is required").max(255),
  account_type: z.enum(ACCOUNT_TYPES),
  opening_balance: z
    .string()
    .regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount")
    .optional()
    .or(z.literal("")),
});

export const balanceSchema = z.object({
  balance: z.string().regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount"),
  effective_date: z.string().min(1, "Date is required"),
  note: z.string().optional(),
});
```

- [ ] **Step 3: Write `frontend/features/accounts/schemas.test.js`**

```javascript
import { describe, expect, it } from "vitest";
import { accountSchema, balanceSchema } from "@/features/accounts/schemas";

describe("accountSchema", () => {
  it("requires a name and a valid type", () => {
    expect(accountSchema.safeParse({ name: "", account_type: "savings" }).success).toBe(false);
    expect(accountSchema.safeParse({ name: "A", account_type: "nope" }).success).toBe(false);
  });
  it("accepts a valid account", () => {
    expect(
      accountSchema.safeParse({ name: "Main", account_type: "savings", opening_balance: "100.00" })
        .success
    ).toBe(true);
  });
});

describe("balanceSchema", () => {
  it("rejects a non-numeric balance", () => {
    expect(balanceSchema.safeParse({ balance: "abc", effective_date: "2026-12-01" }).success).toBe(
      false
    );
  });
});
```

- [ ] **Step 4: Run the schema tests**

Run: `cd frontend && npm test`
Expected: PASS.

- [ ] **Step 5: Write `frontend/features/accounts/hooks.js`**

```javascript
"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createAccount, fetchAccounts, updateBalance } from "@/features/accounts/api";

export function useAccounts(ws) {
  return useQuery({
    queryKey: ["accounts", ws],
    queryFn: () => fetchAccounts(ws),
    enabled: !!ws,
  });
}

export function useCreateAccount(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body) => createAccount(ws, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts", ws] }),
  });
}

export function useUpdateBalance(ws) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }) => updateBalance(ws, id, body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts", ws] }),
  });
}
```

- [ ] **Step 6: Write `frontend/app/(dashboard)/accounts/page.js`**

```javascript
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import {
  ACCOUNT_TYPES,
  accountSchema,
  balanceSchema,
} from "@/features/accounts/schemas";
import {
  useAccounts,
  useCreateAccount,
  useUpdateBalance,
} from "@/features/accounts/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function AccountsPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: accounts, isLoading, isError } = useAccounts(workspaceId);
  const create = useCreateAccount(workspaceId);
  const updateBal = useUpdateBalance(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const [balanceFor, setBalanceFor] = useState(null);

  const accForm = useForm({
    resolver: zodResolver(accountSchema),
    defaultValues: { account_type: "savings" },
  });
  const balForm = useForm({ resolver: zodResolver(balanceSchema) });

  const onCreate = async (data) => {
    await create.mutateAsync({
      name: data.name,
      account_type: data.account_type,
      opening_balance: data.opening_balance || "0.00",
    });
    accForm.reset({ account_type: "savings" });
    setShowForm(false);
  };

  const onBalance = async (data) => {
    await updateBal.mutateAsync({ id: balanceFor, body: data });
    balForm.reset();
    setBalanceFor(null);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load accounts.</div>;

  const columns = [
    { key: "name", header: "Account" },
    { key: "account_type", header: "Type" },
    { key: "current_balance", header: "Balance", render: (r) => <Money value={r.current_balance} /> },
    {
      key: "actions",
      header: "",
      render: (row) => (
        <button
          onClick={() => setBalanceFor(row.id)}
          className="text-sm text-neutral-500 hover:text-neutral-900"
        >
          Update balance
        </button>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="Accounts"
        action={
          <button
            onClick={() => setShowForm((s) => !s)}
            className="rounded bg-neutral-900 px-4 py-2 text-sm text-white"
          >
            {showForm ? "Close" : "Add account"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={accForm.handleSubmit(onCreate)} className="mb-6 flex flex-wrap items-start gap-3">
          <div className="flex flex-col">
            <input {...accForm.register("name")} placeholder="Account name" className="rounded border p-2" />
            {accForm.formState.errors.name && (
              <span className="text-sm text-negative">{accForm.formState.errors.name.message}</span>
            )}
          </div>
          <select {...accForm.register("account_type")} className="rounded border p-2">
            {ACCOUNT_TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
          <input
            {...accForm.register("opening_balance")}
            placeholder="Opening balance"
            className="rounded border p-2"
          />
          <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">
            Save
          </button>
        </form>
      )}

      {accounts.length === 0 ? (
        <EmptyState
          title="No accounts yet"
          description="Add a bank account, wallet or card to start tracking balances."
          actionLabel="Add account"
          onAction={() => setShowForm(true)}
        />
      ) : (
        <DataTable columns={columns} rows={accounts} />
      )}

      {balanceFor && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <form
            onSubmit={balForm.handleSubmit(onBalance)}
            className="w-full max-w-sm rounded bg-white p-6 shadow-lg"
          >
            <p className="mb-4 font-medium">Update balance</p>
            <input {...balForm.register("balance")} placeholder="New balance" className="mb-1 w-full rounded border p-2" />
            {balForm.formState.errors.balance && (
              <span className="text-sm text-negative">{balForm.formState.errors.balance.message}</span>
            )}
            <input
              type="date"
              {...balForm.register("effective_date")}
              className="mb-1 mt-3 w-full rounded border p-2"
            />
            {balForm.formState.errors.effective_date && (
              <span className="text-sm text-negative">
                {balForm.formState.errors.effective_date.message}
              </span>
            )}
            <input {...balForm.register("note")} placeholder="Note (optional)" className="mt-3 w-full rounded border p-2" />
            <div className="mt-5 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setBalanceFor(null)}
                className="rounded border px-4 py-2 text-sm"
              >
                Cancel
              </button>
              <button disabled={updateBal.isPending} className="rounded bg-neutral-900 px-4 py-2 text-sm text-white">
                Save
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 7: Run frontend tests and build**

Run: `cd frontend && npm test && npm run build`
Expected: all tests PASS; build succeeds (routes include `/accounts`, `/family`, `/settings/categories`).

- [ ] **Step 8: Commit**

```bash
git add frontend/
git commit -m "feat(frontend): accounts page with balance update"
```

---

## Self-Review

**1. Spec coverage (against 1A design spec):**
- Family members roster + optional user link → Task 1 (model), Task 2 (self seeding), Task 4 (endpoints), Task 8 (UI) ✓
- Accounts (all 7 types, masked identifier, opening/current balance) → Task 1, Task 5, Task 9 ✓
- Account balance snapshots / history / manual update in one transaction → Task 1 (model), Task 5 (`record_balance`), Task 9 (UI) ✓
- Expense categories per-workspace, seeded defaults, subcategories, archive → Task 1, Task 2 (seed), Task 3 (endpoints), Task 7 (UI) ✓
- Workspace scoping via `require_workspace_access` on every endpoint → Tasks 3, 4, 5 ✓
- Role minimums (viewer/member/admin) → Tasks 3, 4, 5 (and `test_viewer_cannot_create_account`) ✓
- Workspace isolation tests (spec §26 flow 12) → one per module (Tasks 3, 4, 5) ✓
- Soft archive/close, no hard delete → Tasks 3, 4, 5 ✓
- Seeding wired into both creation paths (register + create_workspace) → Task 2 ✓
- Frontend: list/add/empty/loading/error states, Zod validation, no API calls in pages, reusable primitives, workspace context, Money/INR → Tasks 6–9 ✓
- Default currency INR, timezone Asia/Kolkata (inherited from workspace/user) → model defaults in Task 1 ✓
- Never store full account numbers/credentials → `masked_identifier` only; no credential fields in schema (Task 5) ✓

**2. Placeholder scan:** No TBD/TODO. All steps contain complete code. The `balanceFor` inline modal in Task 9 is intentional (ConfirmDialog is for destructive confirms; the balance update needs a form). ✓

**3. Type/name consistency:**
- `require_workspace_access(workspace_id, user, db, min_role=...)` — called with keyword `min_role` throughout (Tasks 3, 4, 5), matching the Phase 0 signature. ✓
- `seed_default_categories(db, workspace_id)` and `create_self_member(db, workspace_id, user, workspace_member)` — defined in Task 2, called in Task 2 steps 3–4 with matching args. ✓
- `create_account(db, workspace_id, data: dict)` and `record_balance(db, account, balance, effective_date, note)` — defined Task 5 step 3, called Task 5 step 4. ✓
- Frontend hook names (`useEnsureWorkspace`, `useCategories`, `useFamilyMembers`, `useAccounts`, `useUpdateBalance`) consistent between definition (Tasks 6–9) and page usage. ✓
- Money decimal fields serialize as strings in JSON (Pydantic `Decimal`); tests assert string values (`"1000.00"`), and the frontend `formatINR(Number(...))` handles string input via `Number()`. ✓
- `ACCOUNT_TYPES` identical between backend regex (Task 5 schema) and frontend list (Task 9 schema). ✓
