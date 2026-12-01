# Family Money Manager — Phase 0 Foundation Design

**Date:** 2026-12-01
**Status:** Approved
**Scope:** Phase 0 only (Foundation). Phases 1–5 follow in later sessions.
**Source spec:** `family_money_manager_claude_build_spec.md`

## 1. Goal

Stand up a running, verified foundation for the Family Money Manager app:
repository structure, local PostgreSQL, FastAPI backend, JavaScript-only
Next.js frontend, Alembic migrations, JWT authentication, and the
identity + workspace data model. No feature modules yet — those begin in
Phase 1.

## 2. Key Decisions

- **Architecture:** Modular monolith. Monorepo with separate `frontend/`
  and `backend/` folders (Option A). Clean module boundaries so the
  product can grow toward multi-family SaaS.
- **Local runtime:** Native local installs (no Docker in Phase 0).
  PostgreSQL local. Redis and Celery deferred — not needed until reminders
  (Phase 2+).
- **Auth:** JWT (email + password) with tokens in `httpOnly` cookies.
  Self-contained, no third-party dependency.
- **Language constraint:** Frontend is JavaScript/JSX only. No TypeScript,
  no `tsconfig.json`, no TS dependencies.
- **Money precision (future):** financial columns will use `NUMERIC(18,2)`
  and Python `Decimal`. Established as convention now; no money tables in
  Phase 0.

## 3. Repository Layout

```
moneymgmt/
├── frontend/                      # Next.js (App Router, JS only)
│   ├── app/
│   │   ├── (auth)/login, register, forgot-password
│   │   ├── (dashboard)/layout.js  # sidebar shell (placeholder for Phase 1)
│   │   └── layout.js, page.js
│   ├── components/ui, layout, common
│   ├── lib/api-client.js, auth.js, utils.js, constants.js
│   ├── hooks/, providers/         # TanStack Query + Auth providers
│   ├── jsconfig.json              # path aliases, NO tsconfig
│   ├── tailwind.config.js, package.json
│   └── vitest.config.js
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI app + health check
│   │   ├── core/                  # config, database, security, permissions,
│   │   │                          #   exceptions, logging
│   │   ├── shared/                # enums, utils, pagination
│   │   └── modules/
│   │       ├── auth/              # router, schemas, service, dependencies
│   │       ├── users/            # models, schemas, repository, service, router
│   │       └── workspaces/       # models, schemas, repository, service,
│   │                             #   router, permissions
│   ├── migrations/                # Alembic
│   ├── tests/
│   ├── requirements.txt, alembic.ini, pytest.ini
├── docs/superpowers/specs/
├── .env.example
├── PROJECT_PLAN.md
├── ARCHITECTURE.md
└── README.md
```

## 4. Data Model (Phase 0)

Identity + workspace tables only. UUID PKs; `created_at`/`updated_at` on
all tables.

### users
- `id` (UUID, PK)
- `email` (unique, indexed), `password_hash`
- `full_name`
- `timezone` (default `Asia/Kolkata`), `currency` (default `INR`)
- `is_active`, `created_at`, `updated_at`

### workspaces
- `id` (UUID, PK)
- `name`, `type` (`personal` | `family`)
- `owner_id` → users.id
- `currency`, `timezone`, `created_at`, `updated_at`

### workspace_members
- `id` (UUID, PK)
- `workspace_id` → workspaces.id (indexed)
- `user_id` → users.id (indexed)
- `role` (`owner` | `admin` | `member` | `viewer`)
- `member_relation` (`self` | `spouse` | `child` | `parent` | `other`)
- `status` (`active` | `invited` | `removed`)
- `created_at`, `updated_at`
- Unique constraint on (`workspace_id`, `user_id`)

### workspace_invitations (schema only in Phase 0; used in Phase 1)
- `id`, `workspace_id`, `email`, `role`, `token`, `status`,
  `expires_at`, `created_at`

### Rules baked in from the start
- Every future financial table carries `workspace_id`.
- All workspace access goes through a
  `require_workspace_access(workspace_id, user, permission)` dependency —
  enforced in the backend, never trusting a browser-supplied
  `workspace_id`.
- On registration: create the user **and** auto-create a default personal
  workspace with the user as `owner` + `member_relation=self`.

## 5. Auth & API Flow

### JWT strategy
- Login issues a short-lived **access token** (~30 min) and a longer
  **refresh token** (~7 days), both set as `httpOnly`, `SameSite=Lax`,
  `Secure`-in-prod cookies.
- Passwords hashed with `passlib[bcrypt]`. Tokens signed with
  `python-jose` (HS256, secret from env).
- `get_current_user` dependency reads the access cookie, validates it,
  loads the user.
- `require_workspace_access(workspace_id, permission)` loads the
  membership row and checks role → 403 if not permitted.

### Phase 0 endpoints (under `/api/v1`)

| Method | Path | Purpose |
|--------|------|---------|
| GET  | `/health` | Liveness + DB connectivity check |
| POST | `/api/v1/auth/register` | Create user + auto personal workspace |
| POST | `/api/v1/auth/login` | Set auth cookies |
| POST | `/api/v1/auth/refresh` | Rotate access token |
| POST | `/api/v1/auth/logout` | Clear cookies |
| GET  | `/api/v1/users/me` | Current user profile |
| GET  | `/api/v1/workspaces` | List workspaces user belongs to |
| POST | `/api/v1/workspaces` | Create a workspace |
| GET  | `/api/v1/workspaces/{id}` | Workspace detail (auth-checked) |

### Response/error envelope
- Success returns the resource/list directly.
- Errors return
  `{ "detail": { "code": "...", "message": "...", "fields": {...} } }`
  with the proper HTTP status.

### Frontend flow
- `lib/api-client.js`: a `fetch` wrapper with `credentials: 'include'`,
  auto-refresh-on-401-once, and a structured error throw.
- `AuthProvider` + TanStack Query `useMe()` hook gate the `(dashboard)`
  layout; unauthenticated users redirect to `/login`.
- Forms use React Hook Form + Zod.

## 6. Testing, Tooling & Run Commands

### Backend tests (Pytest)
- Separate `moneymgmt_test` database; each test in a rolled-back
  transaction.
- Coverage: register creates user + personal workspace; login sets
  cookies; `/users/me` requires auth; **workspace isolation** (user A
  cannot GET user B's workspace → 403); health check returns 200.

### Frontend tests (Vitest + React Testing Library)
- Login form validation (Zod rejects bad email / short password).
- `api-client` refresh-on-401 logic.
- Smoke render of the login page.

### Config & secrets
`.env.example` contains placeholders only:
- `DATABASE_URL`
- `JWT_SECRET`
- `JWT_ACCESS_MINUTES`
- `JWT_REFRESH_DAYS`
- `CORS_ORIGINS`
- `NEXT_PUBLIC_API_BASE_URL`

Local dev value for this environment:
`DATABASE_URL=postgresql://admin:m2n1shlko@localhost:5432/moneymgmt`
(kept in local `.env`, never committed). Backend reads config via
Pydantic `BaseSettings`.

### Local run commands
```bash
# One-time: create databases
createdb moneymgmt && createdb moneymgmt_test

# Backend
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Frontend (second terminal)
cd frontend && npm install && npm run dev   # http://localhost:3000

# Tests
cd backend && pytest
cd frontend && npm test
```

### CI-ready
`pytest` and `npm test` / `npm run build` are the GitHub Actions commands.
No workflow file in Phase 0 — documented only.

## 7. Out of Scope for Phase 0

- Any financial feature module (accounts, income, expenses, budgets, etc.)
- Redis, Celery, background jobs, reminders
- Docker / Nginx / MinIO (added when deploying)
- AI assistant
- Email sending (invitation tokens stored but not emailed yet)

## 8. Definition of Done

- `createdb` + `alembic upgrade head` creates all Phase 0 tables.
- Backend runs; `GET /health` returns 200 with DB connectivity true.
- Register → login → `/users/me` works end-to-end via the frontend.
- A personal workspace is auto-created on registration.
- Workspace isolation test passes (cross-workspace access → 403).
- `pytest` and `npm test` pass.
- `PROJECT_PLAN.md`, `ARCHITECTURE.md`, `.env.example`, `README.md` exist.
