# Phase 1B — Income, Expenses & Transfers Design

**Date:** 2026-12-02
**Status:** Approved
**Scope:** Phase 1B — the "money in / money out" layer of core money management.
**Parent:** Phase 1 (Core money management), decomposed into 1A/1B/1C.
**Builds on:** Phase 0 (auth, workspaces, `require_workspace_access`), Phase 1A
(family members, accounts + balance snapshots, expense categories).

## 1. Context

1A shipped the reference entities (family members, accounts, categories) and
manual balance snapshots. 1B adds the transactions that actually move money:
income receipts, expenses (with split allocations), and transfers between
accounts. 1C (next) adds budgets, the cash-flow report, and the dashboard.

## 2. Key Decisions

- **Balance effect:** posting a transaction adjusts `accounts.current_balance`
  directly and writes an `account_balance_snapshots` row for the audit trail.
  Manual snapshots from 1A still work for corrections.
- **Posting only on paid/received:** `expected` income and `planned` expenses
  have **no** balance effect until posted. Transfers post on create.
- **Split expenses:** one `expenses` row holds the real money leaving the
  account (counted once in totals); optional `expense_allocations` divide that
  amount across members as a breakdown that must sum to the expense amount and
  is **never** added to workspace totals.
- **Corrections:** not-yet-posted transactions are freely editable/deletable.
  A posted transaction cannot be edited in place — it is reversed (writes a
  reversing entry restoring the balance, marks it `reversed`, logs audit) and a
  corrected one is created. `audit_logs` ships in 1B.
- **Transfers** create linked debit/credit movements and are never counted as
  income or expense.
- **Architecture:** follows the 1A domain-module pattern. All balance mutation
  lives in one tested function in the `accounts` module.

## 3. Modules & Shared Mechanics

```
backend/app/modules/
  income/        income_sources + income_transactions
  expenses/      expenses + expense_allocations
  transfers/     transfers (linked debit/credit)
  audit/         audit_logs + record_audit() helper
```

**Shared balance movement** lives in the `accounts` module (which owns
`current_balance`):

```
accounts/service.py::apply_balance_delta(
    db, account, delta: Decimal, effective_date, source, note,
    ref_type: str | None = None, ref_id=None
) -> AccountBalanceSnapshot
```

Adjusts `current_balance` by `delta` and writes an `account_balance_snapshots`
row. Income posts `+amount`, expenses `−amount`, transfers call it twice
(`−from`, `+to`). All balance changes therefore produce a snapshot audit row.

**Audit** is a thin shared module: `audit_logs` table and

```
audit/service.py::record_audit(
    db, workspace_id, actor_user_id, entity_type, entity_id,
    action, changes: dict
) -> None
```

It stores field names and old/new scalar values only — never passwords,
tokens, or full account numbers.

## 4. Data Model

Six new tables + one extension. UUID PKs, `workspace_id`, `created_at`,
`updated_at`, `NUMERIC(18,2)` money, Python `Decimal` arithmetic.

### Extend account_balance_snapshots (1A)
Add `source` values `income|expense|transfer|reversal` (in addition to
`manual|adjustment`), and nullable `ref_type` (str) + `ref_id` (UUID) pointing
back to the originating transaction. One migration.

### income_sources (reusable templates)
- `workspace_id`, `received_by_member_id` → family_members
- `name`, `income_type` (`salary|bonus|business|freelance|rental|interest|other`)
- `default_account_id` → accounts (nullable)
- `frequency` (`one_time|weekly|monthly|yearly`)
- `status` (`active|archived`), `notes` (nullable)

### income_transactions (actual receipts)
- `workspace_id`, `source_id` → income_sources (nullable)
- `received_by_member_id` → family_members
- `name`, `income_type`, `amount`, `currency` (default INR)
- `expected_date` (date, nullable), `received_date` (date, nullable)
- `account_id` → accounts (credited to; required when received)
- `status` (`expected|received|cancelled|reversed`)
- `reversal_of_id` (self-FK, nullable), `reversed_at` (nullable)
- `notes` (nullable)

### expenses
- `workspace_id`, `paid_by_member_id` → family_members
- `beneficiary_member_id` → family_members (nullable)
- `category_id` → expense_categories
- `amount`, `expense_date` (date)
- `account_id` → accounts (payment account)
- `merchant` (nullable), `description` (nullable)
- `is_shared` (bool, default False), `is_recurring` (bool flag only, default False)
- `status` (`planned|paid|cancelled|reversed`)
- `reversal_of_id` (self-FK, nullable), `reversed_at` (nullable)
- `notes` (nullable)

### expense_allocations
- `workspace_id`, `expense_id` → expenses, `member_id` → family_members
- `amount`
- **Invariant:** for an expense with allocations, `sum(amount) == expenses.amount`.
  Allocations are a breakdown only; never added to workspace totals.

### transfers
- `workspace_id`, `from_account_id` → accounts, `to_account_id` → accounts
- `amount`, `transfer_date` (date), `description` (nullable)
- `status` (`completed|reversed`)
- `reversal_of_id` (self-FK, nullable), `reversed_at` (nullable)
- Guards: `from_account_id != to_account_id`, `amount > 0`, both accounts
  active and in the workspace.

### audit_logs
- `workspace_id`, `actor_user_id` → users
- `entity_type` (str), `entity_id` (UUID)
- `action` (`posted|reversed|edited|cancelled`)
- `changes` (JSONB: field → {old, new})
- `created_at`

### Deferred (noted, not built in 1B)
Attachments/receipts (Phase 4 Documents), automatic recurrence generation
(flag stored, no scheduler until Phase 2+), CSV import (Phase 4).

## 5. Posting & Reversal Lifecycle

All arithmetic uses `Decimal`. Every post/reverse/transfer wraps its balance
delta(s) + snapshot(s) + status change + audit row in a single DB transaction
(commit once); a failure rolls back everything — no half-applied movement.

### Income state machine
- `expected` — has `expected_date`, no balance effect, freely editable/deletable.
- `received` — "receive" sets `received_date` + `account_id`, posts
  `apply_balance_delta(+amount, source='income')`; now locked (no in-place edit).
- `cancelled` — only from `expected`; no balance effect.
- `reversed` — from `received`: posts `apply_balance_delta(−amount,
  source='reversal')`, sets `reversed_at`, logs audit; user creates a corrected
  receipt.

### Expense state machine (mirror)
- `planned` — no balance effect, freely editable/deletable.
- `paid` — posts `apply_balance_delta(−amount, source='expense')`; locked.
- `cancelled` — only from `planned`.
- `reversed` — from `paid`: posts `apply_balance_delta(+amount)`, logs audit.

### Transfer
- Posted on create: two deltas in one transaction, `−amount` from source,
  `+amount` to destination. Reverse writes the two opposite deltas.

### Split allocations
- Attached when an expense is created/edited in `planned`/`paid`. If present,
  `sum(allocation.amount) == expense.amount` (else 400). Reversing/cancelling
  leaves allocations intact for history.

## 6. API Endpoints

All under `/api/v1/workspaces/{workspace_id}/...`, guarded by
`require_workspace_access`. Reads `viewer`; create/post/edit `member`;
reverse `admin`. Lists filter + paginate. Error envelope and soft-status
conventions carry over from 1A.

### Income
| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/income-sources` | viewer | List sources |
| POST | `/income-sources` | member | Add source |
| PATCH | `/income-sources/{id}` | member | Edit source |
| POST | `/income-sources/{id}/archive` | admin | Archive source |
| GET | `/income` | viewer | List receipts (filter: member, type, status, date range) |
| POST | `/income` | member | Create (`expected` or `received`) |
| GET | `/income/{id}` | viewer | Detail |
| PATCH | `/income/{id}` | member | Edit (only if not posted; else 409) |
| POST | `/income/{id}/receive` | member | Post receipt → balance +amount |
| POST | `/income/{id}/cancel` | member | Cancel (only from `expected`) |
| POST | `/income/{id}/reverse` | admin | Reverse a received receipt |

### Expenses
| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/expenses` | viewer | List (filter: member, category, status, date range, shared) |
| POST | `/expenses` | member | Create (with optional `allocations[]`; `planned` or `paid`) |
| GET | `/expenses/{id}` | viewer | Detail incl. allocations |
| PATCH | `/expenses/{id}` | member | Edit (only if not posted; else 409) |
| POST | `/expenses/{id}/pay` | member | Post → balance −amount |
| POST | `/expenses/{id}/cancel` | member | Cancel (only from `planned`) |
| POST | `/expenses/{id}/reverse` | admin | Reverse a paid expense |
| GET | `/expenses/category-totals` | viewer | Monthly category totals (filter: month) |

### Transfers
| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/transfers` | viewer | List |
| POST | `/transfers` | member | Create (posts immediately) |
| GET | `/transfers/{id}` | viewer | Detail |
| POST | `/transfers/{id}/reverse` | admin | Reverse |

## 7. Frontend

Three new pages reusing the 1A primitives and per-feature `api`/`schemas`/`hooks`.

```
app/(dashboard)/
  income/page.js
  expenses/page.js
  transfers/page.js
features/
  income/      api.js, schemas.js, hooks.js
  expenses/    api.js, schemas.js, hooks.js, components/AllocationFields.jsx
  transfers/   api.js, schemas.js, hooks.js
components/common/
  StatusBadge.jsx   # expected/planned=amber, received/paid=green,
                    #   reversed/cancelled=neutral
```

- React Hook Form + Zod. Each create form has a status toggle ("Record as paid
  now" vs "Plan for later"; "Mark received now" vs "Expected").
- Account/member/category pickers reuse 1A hooks (`useAccounts`,
  `useFamilyMembers`, `useCategories`).
- `AllocationFields`: optional "Split between members" section; live
  remaining-to-allocate total blocks submit until it equals the expense amount
  (mirrors the backend invariant).
- Posted rows hide Edit and show **Reverse** behind a `ConfirmDialog`;
  `planned`/`expected` rows show Edit/Delete.
- Money coloring: income green, expenses red, transfers neutral (existing
  Tailwind tokens).
- Sidebar: Income and Expenses already present; add **Transfers** under Accounts.

## 8. Testing

Reuses Phase 0/1A fixtures (savepoint-isolated `client`/`db_session`) and the
TDD rhythm.

### Backend (pytest) — money-correctness core
- Income: `expected` → no balance change; `receive` → +amount and a snapshot
  with `source='income'`; `reverse` → balance restored, status `reversed`,
  audit row.
- Expenses: `pay` → −amount; cancel allowed only from `planned` (paid→cancel
  rejected 400); reverse a paid expense restores balance.
- Split invariant: matching-sum allocations succeed; mismatched sum rejected
  400; workspace expense total counts the expense once, not the allocations
  (explicit assertion).
- Transfers: posting moves −from/+to; balances net correctly; `from == to`
  rejected; reverse undoes both; a transfer never appears in income or expense
  totals (explicit assertion).
- Atomicity: a transfer to a non-existent/closed destination rolls back
  entirely — source balance unchanged.
- Posted-lock: PATCH on a `paid` expense / `received` income → 409.
- Workspace isolation + role: user B → 403 on A's income/expenses/transfers; a
  `viewer` blocked from create; reverse requires `admin`.

### Frontend (Vitest + RTL)
- Zod schema tests: income (amount > 0, valid type), expense (amount, category
  required), transfer (from ≠ to, amount > 0), allocation row (positive amount).
- `AllocationFields`: remaining-to-allocate math and submit-blocked-until-balanced.
- `StatusBadge` renders the right color per status.

## 9. Out of Scope for 1B

Budgets, cash-flow report, dashboard aggregates (1C); attachments/receipts;
recurrence automation/scheduling; CSV import; reconciliation against bank
statements.

## 10. Definition of Done

- Migration applies (`alembic upgrade head`).
- All backend + frontend tests pass.
- Live end-to-end: record salary received (balance rises); add a split expense
  paid from an account (balance drops, allocations sum to amount); transfer
  between two accounts (both balances net, not in income/expense totals);
  reverse a posted expense (balance restored, audit row written).
