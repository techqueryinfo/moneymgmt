# Family Money Manager

A responsive web app for Indian individuals and families to manage income,
expenses, budgets, accounts, loans & EMIs, insurance, investments, savings
goals, net worth, reminders, reports and documents.

Built as a **modular monolith**: a FastAPI backend, a JavaScript-only
Next.js frontend, and PostgreSQL. See `ARCHITECTURE.md` for design and
`PROJECT_PLAN.md` for the delivery phases.

> **Status:** Phase 0 (foundation) — authentication and the workspace model.
> Financial feature modules arrive in Phase 1+.

## Tech stack

- **Frontend:** Next.js (App Router), React (JavaScript/JSX only), Tailwind
  CSS, TanStack Query, React Hook Form, Zod, Recharts, Lucide icons.
- **Backend:** Python 3, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2,
  PostgreSQL, JWT auth.

> This project uses **JavaScript only** on the frontend — no TypeScript.

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 14+ running locally

The local `admin` PostgreSQL role needs access to the `moneymgmt` and
`moneymgmt_test` databases. If it cannot create databases, a superuser must
create them once (or grant the privilege):

```bash
# Either grant the privilege...
sudo -u postgres psql -c "ALTER ROLE admin CREATEDB;"
# ...or create the databases directly:
sudo -u postgres psql -c "CREATE DATABASE moneymgmt OWNER admin;" \
                      -c "CREATE DATABASE moneymgmt_test OWNER admin;"
```

## Quick start

Prerequisites above, plus a `.env` created from `.env.example`.

```bash
cp .env.example .env   # then edit DATABASE_URL, JWT_SECRET, etc.
./script.sh
```

`./script.sh` creates the databases (if the role is allowed), installs
dependencies, runs migrations, and starts both the backend
(http://localhost:8000) and the frontend (http://localhost:3000). Press
Ctrl-C to stop both.

## Manual setup

If you prefer to run the services separately:

```bash
# Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Frontend (second terminal)
cd frontend
npm install
npm run dev            # http://localhost:3000
```

API docs (OpenAPI/Swagger) are served at http://localhost:8000/docs.

## Tests

```bash
cd backend && pytest           # backend unit/API tests
cd frontend && npm test        # frontend (Vitest) tests
```

These are the commands a CI pipeline (e.g. GitHub Actions) should run.

## Project layout

```
backend/    FastAPI app (modules: auth, users, workspaces), Alembic migrations
frontend/   Next.js App Router app (JavaScript/JSX only)
docs/       Design specs and implementation plans
script.sh   One-command local launcher
```
