# Architecture

Family Money Manager is a **modular monolith**: one deployable backend and
one frontend, with clean internal module boundaries so the product can grow
toward a multi-family SaaS without a rewrite.

## Topology

```
┌────────────┐      HTTP (JSON, cookies)      ┌──────────────┐
│  Next.js   │  ───────────────────────────▶  │   FastAPI    │
│ (App Router│                                 │  (modular    │
│  JS only)  │  ◀───────────────────────────  │   monolith)  │
└────────────┘                                 └──────┬───────┘
                                                      │ SQLAlchemy
                                                      ▼
                                               ┌──────────────┐
                                               │  PostgreSQL  │
                                               └──────────────┘
```

- **Frontend** (`frontend/`): Next.js App Router, React, JavaScript/JSX
  only. Tailwind for styling, TanStack Query for server state, React Hook
  Form + Zod for forms, Zustand for small client state, Recharts for charts.
- **Backend** (`backend/`): FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2.
  Domain-oriented modules under `app/modules/`.
- **Database**: PostgreSQL. Alembic migrations — no automatic table creation
  in production.

## Backend module boundaries

Each domain module owns its own `router`, `schemas`, `models`, `repository`,
`service`, and (where relevant) `permissions` and `calculations`.

```
backend/app/
  core/        config, database, security, permissions, exceptions, logging
  shared/      enums, utils, pagination
  modules/
    auth/        register/login/refresh/logout, current-user dependency
    users/       user model, /users/me
    workspaces/  workspace + membership + invitation models and endpoints
    (future) accounts, income, expenses, budgets, loans, insurance,
             mutual_funds, investments, savings_goals, net_worth, bills,
             reports, documents, notifications, audit, ai_assistant
```

**Layering rule:** routes stay thin — they validate input and call a
service. Services hold business rules. Repositories perform database access.
Calculation functions are pure and independently tested.

## Data ownership

- Every workspace-owned record carries a `workspace_id`. Records are scoped
  to a workspace, and (where relevant) to the member they belong to.
- Primary keys are UUIDs. Tables carry `created_at` / `updated_at`, and
  `created_by` / `updated_by` / `status` where relevant.
- Money columns use `NUMERIC(18,2)` (higher precision for units/NAV).
  All money math uses Python `Decimal`, never binary floats.

## Authentication

- Email + password. Passwords hashed with bcrypt (`passlib`).
- JWT access (~30 min) and refresh (~7 day) tokens, signed HS256, delivered
  as `httpOnly`, `SameSite=Lax` cookies (`Secure` in production).
- `get_current_user` reads and validates the access cookie on each request.
- `/auth/refresh` rotates the access token using the refresh cookie.

## Authorization

- `require_workspace_access(workspace_id, user, db, min_role=...)` loads the
  caller's active `WorkspaceMember` row and enforces role order
  `viewer < member < admin < owner`.
- **Authorization is enforced in the backend on every data-access path.**
  A `workspace_id` supplied by the browser is never trusted without a
  membership + permission check.

## Financial-data rules

- Never fabricate live balances, NAVs, prices, policy values or loan
  balances. Manual entry and clearly labelled imports only.
- Posted financial transactions are not hard-deleted or silently
  overwritten — reversal/correction workflows instead.
- Transfers between accounts create linked debit/credit entries and are
  never counted as income or expense.
- Split expenses are modelled so workspace totals are never double-counted.
- An audit log records who changed important records, when, and what
  changed — never storing passwords, tokens or unnecessary sensitive values.
- AI features (later phase) are read-only, use backend-calculated totals,
  and never initiate transactions.

## Error & response convention

- Success responses return the resource/list directly.
- Errors return `{"detail": {"code", "message", "fields"}}` with the
  appropriate HTTP status, raised via `app.core.exceptions.api_error`.

## Out of scope for Phase 0

Feature modules (accounts/income/expenses/etc.), Redis, Celery, background
jobs, Docker/Nginx/MinIO, email sending, and the AI assistant. These arrive
in later phases per `PROJECT_PLAN.md`.
