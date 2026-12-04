# Phase 3 — Investments & Savings Design

**Date:** 2026-12-02
**Status:** Approved
**Branch:** phase-3-investments-savings
**Builds on:** Phase 0 (auth, workspaces), 1A (accounts, categories, family members),
1B (income, expenses, transfers, audit), 1C (budgets, reports, dashboard),
2 (loans, insurance).

## 1. Context

Phase 2 added fixed liabilities (loans, insurance). Phase 3 adds the asset side:
mutual fund folios with NAV-based valuation, SIP standing instructions, other
investments (stocks, FD, PPF, gold, NPS, etc.), savings goals with contribution
tracking, and a net worth view that aggregates everything. Account debits/credits
continue to use the established `apply_balance_delta` mechanic.

## 2. Key Decisions

- **Split model:** MF/SIP in dedicated tables (`mutual_fund_folios`,
  `mf_transactions`, `mf_nav_history`, `sips`); other investments in a typed
  `investments` table. MF is the most complex (unit-based, NAV-driven) and
  deserves dedicated structure.
- **Manual NAV:** No market data API. Users enter NAV manually from their fund
  statement. `current_value = current_units × latest_nav`. Folios with no NAV
  entry show `null` value and are excluded from net worth totals (not counted
  as 0).
- **SIP as standing instruction:** `sips` table records what should happen each
  month (amount, frequency, folio, day). Actual investment transactions are
  recorded manually as `mf_transactions`. No auto-generation (scheduler deferred
  to Phase 4).
- **Investment current value:** User-maintained via PATCH. FD projected maturity
  is computed informational (principal × rate × days/365) but does not override
  `current_value`.
- **Goal contributions debit accounts:** Recording a contribution calls
  `apply_balance_delta(−amount)` just like an expense. Reversals restore balance.
- **Net worth liabilities:** Outstanding loan principals from Phase 2
  (`loan.outstanding_principal`) are included as liabilities.
- **Build order:** MF folios + transactions + NAV → SIPs → Other investments →
  Savings goals → Net worth. Each piece is independently useful and testable.

## 3. Modules & Scope

```
backend/app/modules/
  mutual_funds/   mutual_fund_folios, mf_transactions, mf_nav_history, sips
  investments/    investments
  savings_goals/  savings_goals, goal_contributions
  net_worth/      read-only aggregation router (no models)
```

**Out of scope for Phase 3:** automatic SIP execution, broker API integration,
market price feeds, document upload, investment reports (Phase 4).

## 4. Data Model

All tables: UUID PK, `workspace_id`, timestamps. Money `NUMERIC(18,2)`.
Units `NUMERIC(18,6)`. NAV `NUMERIC(18,4)`.

### mutual_fund_folios
- `workspace_id` (indexed), `member_id` → family_members.id nullable
- `fund_name`, `amfi_code` VARCHAR nullable
- `folio_number` VARCHAR nullable
- `fund_type`: `equity|debt|hybrid|liquid|elss|index|other`
- `status`: `active|closed`
- `notes`

### mf_transactions
- `folio_id` (indexed), `workspace_id`, `account_id` → accounts.id nullable
- `transaction_date` DATE
- `transaction_type`: `purchase|redemption|switch_in|switch_out|dividend_reinvest|dividend_payout`
- `units` NUMERIC(18,6)
- `nav` NUMERIC(18,4)
- `amount` NUMERIC(18,2)
- `status`: `recorded|reversed`
- `notes`
- Note: `dividend_reinvest` has no account_id (no cash movement).

### mf_nav_history
- `folio_id` (indexed), `workspace_id`
- `nav_date` DATE, `nav` NUMERIC(18,4)
- Unique constraint: `(folio_id, nav_date)`

### sips
- `folio_id` (indexed), `workspace_id`, `account_id` → accounts.id nullable
- `amount` NUMERIC(18,2)
- `frequency`: `monthly|quarterly`
- `start_date` DATE, `end_date` DATE nullable
- `sip_date` INT (day of month, 1–31)
- `status`: `active|paused|stopped`
- `notes`

### investments
- `workspace_id` (indexed), `member_id` → family_members.id nullable
- `investment_name`, `institution` VARCHAR
- `investment_type`: `stock|fd|ppf|nps|gold|epf|bonds|real_estate|other`
- `reference_number` VARCHAR nullable
- `invested_amount` NUMERIC(18,2)
- `current_value` NUMERIC(18,2) — user-maintained; defaults to `invested_amount`
- `purchase_date` DATE
- `maturity_date` DATE nullable
- `interest_rate` NUMERIC(6,4) nullable — for FD/bonds
- `status`: `active|matured|redeemed|closed`
- `notes`

### savings_goals
- `workspace_id` (indexed), `member_id` → family_members.id nullable
- `goal_name`, `description` TEXT nullable
- `target_amount` NUMERIC(18,2)
- `target_date` DATE
- `status`: `active|completed|cancelled`
- `notes`

### goal_contributions
- `goal_id` (indexed), `workspace_id`, `account_id` → accounts.id
- `contribution_date` DATE
- `amount` NUMERIC(18,2)
- `status`: `recorded|reversed`
- `notes`

## 5. Computation Logic

All arithmetic uses Python `Decimal`.

### MF folio current value
```
current_units = Σ units(purchase, switch_in, dividend_reinvest, status=recorded)
              − Σ units(redemption, switch_out, status=recorded)
latest_nav    = most recent mf_nav_history.nav for this folio (by nav_date)
current_value = current_units × latest_nav  (None if no NAV history)
```

### MF transaction account effects
| transaction_type | account effect | source string |
|---|---|---|
| purchase, switch_in | `apply_balance_delta(−amount)` | `"mf_purchase"` |
| redemption, switch_out, dividend_payout | `apply_balance_delta(+amount)` | `"mf_redeem"` |
| dividend_reinvest | none | — |

Reversals flip sign, set `status=reversed`. All source strings ≤ 16 chars.
Audit action strings: `"buy"`, `"sell"`, `"buy_rev"`, `"sell_rev"`.

### FD projected maturity (informational)
```
days = (today − purchase_date).days
accrued = invested_amount × interest_rate/100 × days/365
projected = invested_amount + accrued
```
Returned on detail endpoint as `projected_maturity`; does not modify `current_value`.

### Net worth snapshot
```
assets = {
  accounts:     Σ account.balance (all accounts in workspace)
  mutual_funds: Σ folio.current_value (folios with NAV data, status=active)
  investments:  Σ investment.current_value (status=active or matured)
  goals:        Σ goal_contributions.amount (recorded, goals with status=active)
}
liabilities = {
  loans: Σ loan.outstanding_principal (status=active)
}
net_worth = Σ assets_values − liabilities.loans
```
Returns per-category breakdown so the frontend can render a split view.

### Goal progress
```
contributed = Σ goal_contributions.amount (status=recorded)
progress_pct = min(contributed / target_amount × 100, 100)
remaining    = max(target_amount − contributed, 0)
days_left    = (target_date − today).days
```

## 6. API Endpoints

All under `/api/v1/workspaces/{workspace_id}/...`.
Reads: `viewer`; writes: `member`; close/archive: `admin`.

### Mutual Funds (`/mutual-funds`)
| Method | Path | Purpose |
|--------|------|---------|
| GET | `/mutual-funds` | List folios (filter: status, member_id) |
| POST | `/mutual-funds` | Create folio |
| GET | `/mutual-funds/{id}` | Detail + current units/value |
| PATCH | `/mutual-funds/{id}` | Edit folio |
| POST | `/mutual-funds/{id}/close` | Close folio (admin) |
| POST | `/mutual-funds/{id}/transactions` | Record transaction (debits/credits account) |
| GET | `/mutual-funds/{id}/transactions` | Transaction history |
| POST | `/mutual-funds/{id}/transactions/{tid}/reverse` | Reverse transaction |
| POST | `/mutual-funds/{id}/nav` | Add manual NAV entry |
| GET | `/mutual-funds/{id}/nav` | NAV history |
| GET | `/mutual-funds/{id}/sips` | List SIPs for folio |
| POST | `/mutual-funds/{id}/sips` | Create SIP standing instruction |
| PATCH | `/mutual-funds/{id}/sips/{sid}` | Edit/pause/stop SIP |

### Investments (`/investments`)
| Method | Path | Purpose |
|--------|------|---------|
| GET | `/investments` | List (filter: type, status, member_id) |
| POST | `/investments` | Create |
| GET | `/investments/summary` | Totals by type |
| GET | `/investments/{id}` | Detail (+ FD projected maturity if applicable) |
| PATCH | `/investments/{id}` | Edit (including update current_value) |
| POST | `/investments/{id}/close` | Close/redeem (admin) |

### Savings Goals (`/savings-goals`)
| Method | Path | Purpose |
|--------|------|---------|
| GET | `/savings-goals` | List (filter: status) |
| POST | `/savings-goals` | Create |
| GET | `/savings-goals/{id}` | Detail + contribution history + progress |
| PATCH | `/savings-goals/{id}` | Edit |
| POST | `/savings-goals/{id}/complete` | Mark complete (admin) |
| POST | `/savings-goals/{id}/contributions` | Record contribution (debits account) |
| GET | `/savings-goals/{id}/contributions` | Contribution history |
| POST | `/savings-goals/{id}/contributions/{cid}/reverse` | Reverse contribution |

### Net Worth (`/net-worth`)
| Method | Path | Purpose |
|--------|------|---------|
| GET | `/net-worth` | Live snapshot: assets breakdown + liabilities + net total |

Note: `/investments/summary` route registered BEFORE `/{id}` to avoid path conflict.

## 7. Frontend

```
app/(dashboard)/
  investments/page.js              # list + create + summary strip by type
  investments/[id]/page.js         # detail: edit current_value, FD projected maturity
  mutual-funds/page.js             # folio cards + total portfolio value
  mutual-funds/[id]/page.js        # 3 tabs: Transactions | NAV History | SIPs
  savings-goals/page.js            # goal cards with progress bars
  savings-goals/[id]/page.js       # detail + contribution history
  net-worth/page.js                # assets vs liabilities breakdown + net total

features/
  investments/
    api.js, schemas.js, hooks.js
  mutual-funds/
    api.js, schemas.js, hooks.js
    components/FolioValueCard.jsx       # current units, NAV date, value
    components/MFTransactionFields.jsx  # units × NAV → auto-fills amount
  savings-goals/
    api.js, schemas.js, hooks.js
    components/GoalProgressBar.jsx      # filled bar + % + days left
  net-worth/
    api.js, hooks.js
    components/NetWorthBreakdown.jsx    # assets/liabilities split, net total
```

**Sidebar:** activate 4 currently-disabled links:
- Investments → `/investments`
- Mutual Funds & SIP → `/mutual-funds`
- Savings Goals → `/savings-goals`
- Net Worth → `/net-worth`

**Key UX:**
- `MFTransactionFields`: entering units + NAV auto-fills amount (units × NAV);
  user can override. `dividend_reinvest` hides account selector.
- `FolioValueCard`: shows current units, latest NAV date, current value.
  No NAV → "Add NAV to see value".
- `GoalProgressBar`: filled bar + percentage + "₹X of ₹Y · N days left".
- Net worth page: Assets column (Accounts, Mutual Funds, Investments, Goals)
  and Liabilities column (Loans). Large net worth figure at bottom.

## 8. Testing

### Backend (pytest)
- **MF transactions:** purchase → account debited, units increase; redemption →
  account credited, units decrease; can't redeem more units than held; reverse →
  account restored, units restored.
- **MF valuation:** current_value = units × latest_nav; folio with no NAV →
  `current_value: null`.
- **SIP lifecycle:** create, pause, stop.
- **Investments:** create FD → current_value defaults to invested_amount; PATCH
  updates current_value; summary totals by type correct; close rejects further
  PATCH.
- **Goal contributions:** record → account debited, contributed total increases;
  reverse → restored; completed goal rejects new contributions.
- **Net worth:** snapshot includes accounts + MF (with NAV) + investments −
  loan outstanding; folio with no NAV excluded; closed/redeemed investments
  excluded.
- **Workspace isolation:** user B → 403.
- **Role checks:** viewer blocked from all write endpoints.

### Frontend (Vitest)
- MF schema: units > 0, nav > 0, amount > 0, transaction_type required.
- Investment schema: invested_amount > 0, purchase_date required.
- Goal schema: target_amount > 0, target_date required.
- `GoalProgressBar` renders correct percentage and "days left".
- `MFTransactionFields` auto-computes amount from units × NAV.

## 9. Definition of Done

- Migration applies (`alembic upgrade head`).
- All backend + frontend tests pass.
- Live end-to-end: create an ELSS folio → record a purchase transaction →
  account debited → add NAV entry → current value shows → create a SIP →
  close the SIP. Create an FD investment → update current value → summary
  totals correct. Create a savings goal → record two contributions → progress
  bar fills. Net worth page shows correct assets, liabilities, and net total.
