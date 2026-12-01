# Phase 1A — Family Members, Accounts & Categories Design

**Date:** 2026-12-01
**Status:** Approved
**Scope:** Phase 1A only — the foundation entities for core money management.
**Parent:** Phase 1 (Core money management), decomposed into 1A/1B/1C.
**Builds on:** Phase 0 (auth, workspaces, `require_workspace_access`).

## 1. Context & Decomposition

Phase 1 ("Core money management") is decomposed into three sub-plans built
in dependency order, each producing working, testable software:

- **1A (this spec):** Family members, Accounts, Expense categories — the
  entities that later modules reference. No money movement yet.
- **1B:** Income, Expenses (with split allocations), Transfers — money in/out
  with balance effects.
- **1C:** Budgets, cash-flow report, dashboard summary cards/charts.

1A is intentionally free of transactions so the roster, accounts and
category reference data are solid before money starts moving in 1B.

## 2. Key Decisions

- **Family member model:** a separate `family_members` roster scoped by
  workspace, with an optional link to a login user. `workspace_members`
  continues to mean "who can access + their role"; `family_members` means
  "a person whose finances are tracked." A family member may optionally
  link to a `workspace_member`/`user` if that person can log in.
- **Categories:** per-workspace, seeded with the ~19 default categories on
  workspace creation. Users may rename, add, archive freely. Optional
  one-level subcategories.
- **Balances in 1A:** maintained manually via balance-update snapshots
  (no transactions yet). 1B transactions will also move `current_balance`.
- **Architecture:** follows the Phase 0 domain-module pattern exactly
  (`models` → `repository` → `service` → `router` → `schemas` → `tests`).

## 3. Backend Modules & Workspace Scoping

Three new modules under `backend/app/modules/`:

```
family/        family_members roster
accounts/      accounts + balance snapshots
categories/    expense_categories (seeded per workspace)
```

**Workspace scoping — central rule.** Every new table carries
`workspace_id`. Every endpoint nests the workspace in the path
(`/api/v1/workspaces/{workspace_id}/...`) and calls
`require_workspace_access(workspace_id, user, db, min_role=...)` before any
data access. Role minimums: reads `viewer`, writes `member`, archive/close
`admin`. A `workspace_id` is never trusted from the request body — only
from the path, after the access check.

**Seeding hook.** Workspace creation happens in two Phase 0 places:
`auth/service.py::register_user` (auto personal workspace) and
`workspaces/service.py::create_workspace`. Both will additionally call:

- `categories/service.py::seed_default_categories(db, workspace_id)` —
  inserts the default categories with `is_default=True`.
- `family/service.py::create_self_member(db, workspace_id, user)` —
  inserts a `relation='self'` family member linked to the owner's user and
  workspace_member.

This is a targeted touch of existing creation paths, not a refactor.

## 4. Data Model

All tables: `id` (UUID PK), `workspace_id`, `created_at`, `updated_at`.
Money columns `NUMERIC(18,2)`.

### family_members
- `workspace_id` → workspaces.id (indexed)
- `user_id` → users.id, **nullable** (set only if the person can log in)
- `workspace_member_id` → workspace_members.id, **nullable**
- `name` (str), `relation` (`self`|`spouse`|`child`|`parent`|`other`)
- `status` (`active`|`archived`, default `active`)
- Partial unique index: at most one `relation='self'` per workspace
  (`WHERE relation = 'self'`).

### accounts
- `workspace_id` (indexed)
- `owner_member_id` → family_members.id, **nullable** (shared accounts may
  have none)
- `name`, `institution` (nullable)
- `account_type` (`savings`|`salary`|`current`|`cash_wallet`|
  `fd_reference`|`credit_card`|`other`)
- `currency` (default `INR`)
- `opening_balance` NUMERIC(18,2), `current_balance` NUMERIC(18,2)
- `masked_identifier` (nullable free text, e.g. `••••1234` — never full
  numbers or credentials)
- `is_shared` (bool, default False)
- `status` (`active`|`closed`, default `active`)
- `notes` (nullable)

### account_balance_snapshots
- `account_id` → accounts.id (indexed), `workspace_id`
- `balance` NUMERIC(18,2)
- `effective_date` (date)
- `source` (`manual`|`adjustment`, default `manual`)
- `note` (nullable)

On create-account: write an initial snapshot (`source='manual'`,
`effective_date = today`) and set `current_balance = opening_balance`.
On balance update: write a snapshot **and** update `accounts.current_balance`
in one DB transaction.

### expense_categories
- `workspace_id` (indexed)
- `name`
- `parent_id` → expense_categories.id, **nullable** (one-level
  subcategories)
- `is_default` (bool — seeded vs user-created)
- `status` (`active`|`archived`, default `active`)
- Unique index on (`workspace_id`, `parent_id`, `name`).

### Default categories (seeded)
Grocery, Food and dining, Rent, Electricity, Water, Gas, Mobile and
internet, Fuel, Transport, Medical, Education, School fees, Shopping,
Entertainment, Travel, Household maintenance, Personal care, Donations,
Other.

### Security (spec §10)
Never store passwords, UPI PINs, CVVs, or full card/account numbers — only
a user-typed `masked_identifier`.

## 5. API Endpoints

All under `/api/v1/workspaces/{workspace_id}/...`, guarded by
`require_workspace_access`. Lists paginate + filter; writes validate on the
backend. Error envelope `{detail:{code,message,fields}}`. Archive/close are
soft; no hard deletes.

### Family members
| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/family-members` | viewer | List (filter: relation, status) |
| POST | `/family-members` | member | Add a person |
| GET | `/family-members/{id}` | viewer | Detail |
| PATCH | `/family-members/{id}` | member | Edit name/relation |
| POST | `/family-members/{id}/archive` | admin | Archive (soft) |

### Accounts
| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/accounts` | viewer | List (filter: type, status, owner_member_id) |
| POST | `/accounts` | member | Create (opening=current, initial snapshot) |
| GET | `/accounts/{id}` | viewer | Detail |
| PATCH | `/accounts/{id}` | member | Edit metadata (not balance) |
| POST | `/accounts/{id}/balance` | member | Record balance update |
| GET | `/accounts/{id}/balance-history` | viewer | Snapshot history |
| POST | `/accounts/{id}/close` | admin | Mark closed |

### Categories
| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/categories` | viewer | List (parents + children) |
| POST | `/categories` | member | Add category/subcategory |
| PATCH | `/categories/{id}` | member | Rename / reparent |
| POST | `/categories/{id}/archive` | admin | Archive |

## 6. Frontend

Three dashboard sections, each with list + add/edit form (React Hook Form +
Zod), empty state with CTA, loading + error states, and a confirm dialog
for archive/close (spec §25).

```
app/(dashboard)/
  family/page.js
  accounts/page.js
  settings/categories/page.js
features/
  family/      api.js, schemas.js, hooks.js, components/
  accounts/    api.js, schemas.js, hooks.js, components/
  categories/  api.js, schemas.js, hooks.js, components/
components/
  common/      DataTable, EmptyState, ConfirmDialog, PageHeader, Money
  ui/          Dialog, Drawer, Input, Select, Button (shadcn-style, JS)
```

- **Reusable primitives built here** (used by every later module):
  `DataTable`, `EmptyState`, `ConfirmDialog`, `PageHeader`, and a `Money`
  component rendering INR via the existing `formatINR`.
- Each feature folder owns its `api.js` (calls via `apiFetch`), `schemas.js`
  (Zod), and `hooks.js` (TanStack Query). No API calls in page components
  (spec §23).
- **Workspace context:** a `useActiveWorkspace()` Zustand hook holds the
  selected `workspace_id` (defaults to the user's personal workspace from
  `GET /workspaces`); feature hooks read it to build URLs. This also seeds
  the workspace selector the dashboard needs in 1C.
- Categories live under **Settings** (reference data); Family and Accounts
  are top-level nav items (already in the sidebar).

## 7. Testing

Reuses Phase 0 fixtures (`client` / `db_session` with savepoint isolation)
and the TDD rhythm (failing test → implement → pass → commit).

### Backend (pytest)
- **Seeding:** registering a user seeds the default categories and a `self`
  family member linked to the owner.
- **Family:** create/list/edit/archive; archived excluded from default
  list; only one `self` per workspace enforced.
- **Accounts:** create sets `current_balance = opening_balance` + initial
  snapshot; a balance update writes a snapshot and updates `current_balance`
  in one transaction; balance-history ordering.
- **Categories:** create subcategory under a parent; duplicate name in same
  parent rejected; archive.
- **Workspace isolation (spec §26 flow 12):** user B → 403 on A's
  `/family-members`, `/accounts`, `/categories` (one test per module).
- **Role enforcement:** a `viewer` is blocked (403) from a write endpoint.

### Frontend (Vitest + RTL)
- Zod schema tests per form (account requires name + type; category name
  non-empty; family member relation enum).
- `Money` renders `₹1,25,000`-style grouping.
- Smoke render of each list page's empty state.

## 8. Out of Scope for 1A

Income, expenses, transfers (1B); budgets, reports, dashboard aggregates
(1C); account reconciliation against real transactions (needs 1B);
multi-workspace invitation UI; CSV import.

## 9. Definition of Done

- Migration applies; `alembic upgrade head` creates the four tables.
- Registering a user seeds default categories + a `self` family member.
- All backend + frontend tests pass.
- Live flow works end-to-end, scoped to the active workspace: create a
  family member; create an account; record a balance update and view
  history; add/rename/archive a category.
