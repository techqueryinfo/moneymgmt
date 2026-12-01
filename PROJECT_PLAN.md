# Family Money Manager — Project Plan

A modular-monolith web app for Indian families to manage income, expenses,
budgets, accounts, loans, insurance, investments, savings goals, net worth,
reminders, reports and documents.

See `family_money_manager_claude_build_spec.md` for the full specification
and `docs/superpowers/` for the design and phase plans.

## Delivery Phases

- [ ] **Phase 0 — Foundation** _(in progress)_
  - Repo structure, local PostgreSQL, FastAPI backend, JS-only Next.js
    frontend, Alembic migrations, JWT auth, identity + workspace model,
    one-command launcher.
- [ ] **Phase 1 — Core money management**
  - Dashboard shell, family members, accounts, income, expenses,
    categories, transfers, budgets, basic cash-flow report.
- [ ] **Phase 2 — Loans & insurance**
  - Loans, EMI calculation/schedule, EMI payments & prepayments,
    insurance/LIC policies, premium schedules & reminders.
- [ ] **Phase 3 — Investments & savings**
  - Mutual funds & folios, MF transactions, manual NAV history, SIPs,
    other investments, savings goals, net worth.
- [ ] **Phase 4 — Reports & documents**
  - Financial calendar, notifications, document storage, CSV import/export,
    advanced reports, audit-history screens.
- [ ] **Phase 5 — Intelligence & SaaS readiness**
  - Read-only AI assistant, spending insights, forecasting, subscription
    plans, admin/ops dashboard, optional integrations.

## Phase 0 Task Checklist

See `docs/superpowers/plans/2026-12-01-family-money-manager-phase0.md` for
the detailed, step-by-step plan. High level:

1. [x] Repo scaffolding, docs, `.gitignore`, `.env.example`
2. [ ] Backend skeleton, config, database, health check
3. [ ] Identity + workspace models and Alembic migration
4. [ ] Security helpers (password hashing + JWT)
5. [ ] Auth dependencies + workspace permission guard
6. [ ] Auth endpoints (register, login, refresh, logout)
7. [ ] Users & workspaces endpoints + isolation test
8. [ ] Next.js JS-only scaffold + Tailwind + providers
9. [ ] API client, auth pages, dashboard shell
10. [ ] One-command launcher `script.sh`

## Assumptions (Phase 0)

These decisions were made during brainstorming to keep the MVP lean. They
can be revisited later without rework:

- **No Docker in Phase 0.** Local native installs of PostgreSQL, Python and
  Node. Docker/Nginx/MinIO are added when deploying to a VPS/AWS.
- **Redis and Celery deferred.** Not needed until reminders/background jobs
  (Phase 2+). No scheduled tasks in Phase 0.
- **Authentication:** JWT (email + password) stored in httpOnly cookies.
- **Workspace invitations:** table + schema exist, but invitation emails are
  not sent in Phase 0 (no email adapter yet).
- **Database role:** the local `admin` PostgreSQL role must be able to reach
  the `moneymgmt` and `moneymgmt_test` databases. If it lacks `CREATEDB`,
  a superuser must create those databases (or grant `CREATEDB`) once.
