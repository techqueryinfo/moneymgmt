# Phase 1C — Budgets, Cash-Flow Report & Dashboard Design

**Date:** 2026-12-02
**Status:** Approved
**Scope:** Phase 1C — the read-only aggregation layer that completes Phase 1,
plus budgets (the only new stored data).
**Parent:** Phase 1 (Core money management), decomposed into 1A/1B/1C.
**Builds on:** Phase 0 (auth, workspaces), 1A (accounts, categories,
family members), 1B (income, expenses + allocations, transfers, audit).

## 1. Context

1A shipped reference entities; 1B shipped money movement. 1C adds budgeting
and the read-only views that turn the recorded data into insight: budget
utilization, a basic cash-flow report, and the monthly dashboard (summary
cards, charts, safe-to-spend). This completes Phase 1.

## 2. Key Decisions

- **Budgets:** a `budgets` row per period (month/quarter/year) with an
  optional overall limit; `budget_categories` rows for per-category limits.
  "Actual" spending is computed live from paid expenses in the period
  (reusing the 1B category-totals query). No stored/snapshotted actuals.
- **Everything else is read-only aggregation** over 1A/1B records — reports
  and dashboard add no tables. Every number is traceable to underlying
  records (spec §18).
- **Safe-to-spend (simplified, clearly labeled):**
  `available cash + upcoming expected income − planned (unpaid) expenses −
  user reserve`. The savings/investment term is omitted until Phase 3 and
  the result is labeled `excludes_planned_savings`. Missing data yields an
  `insufficient_data` flag, not a misleading number (spec §6).
- **Reserve** is an optional query param (default 0), persisted client-side
  in `localStorage`; it can graduate to a workspace setting later.
- **Carry-forward** is a stored flag only in 1C (default off); no
  cross-period rollover math yet.
- **Architecture:** follows the established domain-module pattern. A shared
  `period_bounds` helper is introduced and reused by budgets, reports,
  dashboard, and the refactored 1B `category_totals`.

## 3. Modules & Scope

```
backend/app/modules/
  budgets/      budgets + budget_categories (new tables); utilization computed live
  reports/      no tables — cash-flow aggregation
  dashboard/    no tables — monthly summary, safe-to-spend, recent activity
backend/app/shared/
  periods.py    period_bounds(period_type, anchor_date) -> (start, end)
```

**Out of scope for 1C** (later phases): advanced/all reports and CSV export
(Phase 4 — 1C ships only the basic cash-flow report per the Phase 1 delivery
list); reminders/upcoming-bills widget (needs Phase 2 + Phase 4 calendar);
savings/investment term in safe-to-spend (Phase 3); budget carry-forward
rollover math.

## 4. Shared Period Helper

`app/shared/periods.py`:

```
period_bounds(period_type: str, anchor: date) -> tuple[date, date]
```

Returns `(start, end_exclusive)` for `month|quarter|year` containing/ anchored
at `anchor`. Pure and unit-tested. The 1B `expenses.repository.category_totals`
is refactored to accept a `(start, end)` window derived from this helper so
month math lives in one place.

## 5. Data Model

Two new tables. UUID PKs, `workspace_id`, timestamps, `NUMERIC(18,2)` money.

### budgets
- `workspace_id` (indexed)
- `name`
- `period_type` (`month|quarter|year`)
- `period_start` (date anchor; end derived via `period_bounds`)
- `overall_limit` (NUMERIC(18,2), nullable)
- `carry_forward` (bool, default False)
- `alert_thresholds` (JSONB, default `[70, 90, 100]`)
- `status` (`active|archived`, default `active`)
- Unique index on (`workspace_id`, `period_type`, `period_start`).

### budget_categories
- `workspace_id` (indexed)
- `budget_id` → budgets.id (indexed)
- `category_id` → expense_categories.id
- `limit_amount` (NUMERIC(18,2))
- Unique index on (`budget_id`, `category_id`).

### Computed at read time (never stored)
For a budget: resolve its period, pull paid-expense totals (overall +
per category), then derive per line and overall: `actual`,
`remaining = limit − actual`, `percent_used`, and `status`
(`within|near|over`) from `alert_thresholds`. A budget limit is never
treated as an expense (spec §9).

## 6. Computation Logic

All pure, deterministic, `Decimal`-based.

### Budget utilization — `budgets/service.py::compute_budget(db, budget)`
- Period window from `period_bounds`.
- Per `budget_categories` line: `actual` = category's paid total (0 if none);
  `remaining = limit − actual`; `percent_used = round(actual/limit*100, 1)`
  (0 when limit is 0); `status`: `over` if `percent_used >= 100`, else `near`
  if `>= near_threshold` (the largest alert threshold < 100, default 90),
  else `within`.
- Overall line uses `overall_limit` vs. the period's total paid expenses.
- Returns `{overall: {...}, categories: [{category_id, limit, actual,
  remaining, percent_used, status}, ...]}`.

### Cash-flow — `reports/service.py::cash_flow(db, workspace_id, period_type, anchor)`
- `income_received` = Σ `received` income in period.
- `expenses_paid` = Σ `paid` expenses in period.
- `net = income_received − expenses_paid`.
- `by_category` = paid-expense totals; `income_by_type` = received income by
  type. Transfers excluded by status filters.

### Safe-to-spend — `dashboard/service.py::safe_to_spend(db, workspace_id, reserve)`
```
available_cash  = Σ current_balance of active accounts
upcoming_income = Σ expected income with expected_date >= today
                    and <= end of current month
committed_out   = Σ planned (unpaid) expenses with expense_date >= today
safe_to_spend   = available_cash + upcoming_income − committed_out − reserve
```
- Returns the figure plus all components; `excludes_planned_savings: true`
  always; `insufficient_data: true` when there are no active accounts (UI
  shows the "add your balances/commitments" message instead of a number).

## 7. API Endpoints

All under `/api/v1/workspaces/{workspace_id}/...`, guarded by
`require_workspace_access`. Reads `viewer`; budget writes `member`;
archive `admin`.

### Budgets
| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/budgets` | viewer | List (filter: status) |
| POST | `/budgets` | member | Create (period + optional category lines) |
| GET | `/budgets/{id}` | viewer | Budget with computed utilization |
| PATCH | `/budgets/{id}` | member | Edit limits/thresholds/category lines |
| POST | `/budgets/{id}/archive` | admin | Archive |

### Reports
| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/reports/cash-flow?period_type=&anchor=` | viewer | Income, expenses, net, by-category, income-by-type |

### Dashboard
| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/dashboard/summary?month=&reserve=` | viewer | Cards + chart data + recent activity for the month |

Dashboard summary response includes: total income received, total expenses
paid, net, total current balances, safe-to-spend (with components +
`excludes_planned_savings`/`insufficient_data`), income-vs-expenses,
expense category breakdown, active-budget overall utilization (or null),
and recent transactions (~10 latest across income/expenses/transfers, each
tagged by `kind`). `reserve` defaults to 0; `month` is `YYYY-MM`.

## 8. Frontend

Reuses all existing primitives; adds Recharts for two charts.

```
app/(dashboard)/
  dashboard/page.js      # replace Phase 0 placeholder with the real dashboard
  budgets/page.js        # list + create + utilization
  reports/page.js        # cash-flow with period selector
features/
  budgets/     api.js, schemas.js, hooks.js,
               components/BudgetCategoryFields.jsx, components/UtilizationBar.jsx
  reports/     api.js, hooks.js
  dashboard/   api.js, hooks.js
components/
  charts/      IncomeExpenseChart.jsx (bar), CategoryPieChart.jsx (pie)
  common/      SummaryCard.jsx, MonthSelector.jsx
```

- **Dashboard:** `MonthSelector` drives the summary query; a reserve input
  (persisted to `localStorage`) feeds safe-to-spend. `SummaryCard` row
  (Income, Expenses, Net, Balances, Safe-to-spend). Safe-to-spend card shows
  its component breakdown + "excludes planned savings" note, or the
  "add your balances/commitments" message when `insufficient_data`.
  `IncomeExpenseChart` + `CategoryPieChart`. Overall budget utilization strip
  and a recent-transactions table (kind-tagged).
- **Budgets:** list; create form with period selector + `BudgetCategoryFields`
  (category+limit rows); detail renders `UtilizationBar` per category
  (green within / amber near / red over).
- **Reports:** period selector + cash-flow numbers (income, expenses, net) and
  a category breakdown table. CSV export deferred to Phase 4 (noted on page).
- Color semantics: green positive/within, red negative/over, amber near-limit.

## 9. Testing

Reuses Phase 0/1A/1B fixtures and TDD rhythm.

### Backend (pytest)
- `period_bounds` (pure): month/quarter/year start+end incl. Dec→Jan and
  quarter boundaries; covers the `category_totals` refactor.
- Budget utilization: ₹5,000 Grocery line; ₹2,000 paid → within (40.0);
  ₹4,800 → near; ₹5,500 → over; out-of-period expense excluded.
- Budget write/validation: create with lines; duplicate category line
  rejected; archive hides it; a budget limit is not counted as an expense.
- Cash-flow: in-period income/expenses give correct net; a transfer does not
  affect income/expenses/net (explicit assertion).
- Safe-to-spend: equals `cash + upcoming_income − committed − reserve`;
  reserve subtracts; `insufficient_data` when no active accounts;
  `excludes_planned_savings` always true.
- Dashboard summary: returns all card fields + recent transactions tagged by
  kind; month filter scopes totals.
- Workspace isolation + role: user B → 403 on budgets/reports/dashboard;
  `viewer` blocked from creating a budget.

### Frontend (Vitest + RTL)
- Budget Zod schema (name + period required; category limit positive).
- `UtilizationBar` color per status.
- `SummaryCard` renders a `Money` value; safe-to-spend shows the
  "insufficient data" message when flagged.
- Smoke render of each chart wrapper with sample data.

## 10. Definition of Done

- Migration applies (`alembic upgrade head`).
- All backend + frontend tests pass.
- Live end-to-end: create a budget and watch utilization change after paying
  an expense; open the dashboard for a month and see correct cards, charts,
  safe-to-spend breakdown, and recent transactions; view the cash-flow report
  with `net = income − expenses` and transfers excluded.
