# Phase 2 — Loans & EMI + Insurance & LIC Design

**Date:** 2026-12-02
**Status:** Approved
**Branch:** phase-2-loans-insurance
**Builds on:** Phase 0 (auth, workspaces), 1A (accounts, categories, family members),
1B (income, expenses, transfers, audit), 1C (budgets, reports, dashboard).

## 1. Context

Phase 1 delivered core money movement and the dashboard. Phase 2 adds the two
largest fixed-liability modules for Indian families: loan EMI tracking and
insurance premium management. Both debit account balances (via the established
`apply_balance_delta` mechanic) so the dashboard safe-to-spend and account
balances stay accurate automatically.

## 2. Key Decisions

- **Outstanding balance:** Calculated from recorded payments (original principal
  − Σ principal portions of EMI/prepayments with status=recorded). User can
  record a lender-statement balance override at any point without deleting
  history; the latest override with `effective_date ≤ today` takes precedence.
  Stored onto `loan.outstanding_principal` after each mutation for fast reads,
  always recomputable from history.
- **Payments debit accounts:** Recording an EMI payment, prepayment, or
  insurance premium calls `apply_balance_delta(−amount)` on the chosen account,
  just like a 1B expense. Reversals restore the balance.
- **Segmented amortization:** Rate changes create new segments. Each segment
  uses the actual recorded (or override) balance as its opening balance. The
  full schedule is labeled `is_estimate: true` with a visible warning.
  Historical payments are never silently rewritten.
- **No reminders in Phase 2:** Upcoming EMI / premium due calendar deferred to
  Phase 4 (requires Celery + calendar module per spec §17).
- **No document upload in Phase 2:** Deferred to Phase 4 (file storage).
- **No net worth liabilities widget in Phase 2:** Outstanding loan principal
  feeds into net worth in Phase 3.

## 3. Modules & Scope

```
backend/app/modules/
  loans/       loans, loan_rate_changes, loan_payments, loan_prepayments,
               loan_balance_overrides; calculator.py (pure EMI math)
  insurance/   insurance_policies, policy_payments
```

Both follow the established router → service → repository pattern.

**Out of scope for Phase 2:** reminders, document upload, net worth liabilities,
dashboard EMI/premium widgets (Phase 4), loan reports (Phase 4).

## 4. Data Model

All tables: UUID PK, `workspace_id`, timestamps. Money `NUMERIC(18,2)`.

### loans
- `workspace_id` (indexed), `member_id` → family_members.id
- `lender`, `loan_name`
- `loan_type`: `home|car|personal|education|gold|two_wheeler|other`
- `reference_number` (masked in UI)
- `original_principal`, `disbursed_amount` NUMERIC(18,2)
- `current_rate` NUMERIC(6,4) — annual %, e.g. 8.5000
- `rate_type`: `fixed|floating`
- `tenure_months` INT
- `start_date` DATE, `first_emi_date` DATE, `emi_due_day` INT (1–31)
- `emi_amount` NUMERIC(18,2) — calculated or user-overridden
- `processing_fee` NUMERIC(18,2) nullable
- `outstanding_principal` NUMERIC(18,2) — maintained by service, recomputable
- `status`: `active|closed|written_off`
- `notes`

### loan_rate_changes
- `loan_id` (indexed), `workspace_id`
- `old_rate`, `new_rate` NUMERIC(6,4)
- `effective_date` DATE
- `notes`
- Ordered by `effective_date asc` to build segments.

### loan_payments
- `loan_id` (indexed), `workspace_id`, `account_id` → accounts.id
- `payment_date` DATE
- `total_amount`, `principal_amount`, `interest_amount` NUMERIC(18,2)
- `status`: `recorded|reversed`
- `notes`
- Note: `principal_amount + interest_amount` need not equal `total_amount`
  (rounding, charges); all three are stored independently.

### loan_prepayments
- `loan_id` (indexed), `workspace_id`, `account_id` → accounts.id
- `payment_date` DATE, `amount` NUMERIC(18,2)
- `status`: `recorded|reversed`
- `notes`

### loan_balance_overrides
- `loan_id` (indexed), `workspace_id`
- `effective_date` DATE, `balance` NUMERIC(18,2)
- `source` VARCHAR (e.g. "lender statement Nov 2026")
- `notes`
- The latest override with `effective_date ≤ today` takes precedence over
  the calculated balance. Amortization segments use override as opening
  balance when present.

### insurance_policies
- `workspace_id` (indexed), `member_id` → family_members.id
- `insured_member_ids` JSONB — array of member UUID strings
- `provider`, `policy_name`
- `policy_type`: `lic|life|term|health|vehicle|home|accident|ulip|endowment|other`
- `reference_number` (masked in UI)
- `sum_assured`, `coverage_amount`, `premium_amount` NUMERIC(18,2)
- `premium_frequency`: `monthly|quarterly|half_yearly|yearly`
- `premium_due_date` INT (day of month)
- `start_date` DATE, `end_date` DATE nullable
- `nominee_name`, `nominee_relationship` VARCHAR nullable
- `payment_account_id` → accounts.id nullable
- `status`: `active|lapsed|surrendered|matured|archived`
- `notes`

### policy_payments
- `policy_id` (indexed), `workspace_id`, `account_id` → accounts.id
- `payment_date` DATE, `amount` NUMERIC(18,2)
- `period_from`, `period_to` DATE — premium period covered
- `status`: `recorded|reversed`
- `notes`

## 5. Computation Logic

All arithmetic uses Python `Decimal`. Amortization always labeled `is_estimate`.

### EMI formula — `loans/calculator.py::emi_amount(principal, annual_rate, tenure_months) -> Decimal`
```
r = annual_rate / 12 / 100
EMI = P × r × (1+r)^n / ((1+r)^n − 1)
```
Edge case: `r = 0` → `P / n`. Returns `Decimal` rounded to 2 places. Pure
function; no DB access.

### Amortization segment — `loans/calculator.py::amortize_segment(opening_balance, annual_rate, emi, months) -> list[dict]`
Each row: `{month, opening_balance, emi, principal, interest, closing_balance}`.
`interest = opening_balance × annual_rate / 12 / 100`; `principal = emi − interest`;
`closing_balance = opening_balance − principal`. Last row: principal absorbs
rounding remainder. Returns `is_estimate: True`.

### Segmented schedule — `loans/service.py::loan_schedule(db, loan) -> dict`
1. Collect `loan_rate_changes` ordered by `effective_date asc`.
2. For each segment: determine `opening_balance` (latest `loan_balance_override`
   with `effective_date ≤ segment_start`, else running calculated balance from
   prior segment), rate, EMI; call `amortize_segment`.
3. Return `{segments: [...], is_estimate: True, warning: "Calculated estimate — your lender's statement is authoritative"}`.

### Outstanding principal — `loans/service.py::calc_outstanding(db, loan) -> Decimal`
1. Take the latest `loan_balance_override` with `effective_date ≤ today` as
   anchor (or `loan.original_principal` if none).
2. Subtract `principal_amount` from each `LoanPayment` and `amount` from each
   `LoanPrepayment` with `payment_date > anchor_date` and `status = recorded`.
3. Result stored to `loan.outstanding_principal` after each mutation.

### Record EMI payment — `loans/service.py::record_payment(db, loan, account, data, actor_id)`
Creates `LoanPayment`; calls:
- `apply_balance_delta(db, account, -total_amount, payment_date, source="loan_payment", ref_type="loan_payment", ref_id=payment.id)`
- `record_audit(...)`
- `loan.outstanding_principal = calc_outstanding(db, loan)`
All in one `db.commit()`.

### Reverse payment
Applies `+total_amount` delta, sets `status = reversed`, recalculates
outstanding. No deletion of history.

### Insurance premium — `insurance/service.py::record_premium(db, policy, account, data, actor_id)`
Same pattern: `apply_balance_delta(−amount, source="insurance_premium",
ref_type="policy_payment", ref_id=payment.id)` + audit + `db.commit()`.

## 6. API Endpoints

All under `/api/v1/workspaces/{workspace_id}/...`.
Reads: `viewer`; writes: `member`; close/archive: `admin`.

### Loans
| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/loans` | viewer | List (filter: status) |
| POST | `/loans` | member | Create |
| GET | `/loans/{id}` | viewer | Detail with live outstanding |
| PATCH | `/loans/{id}` | member | Edit |
| POST | `/loans/{id}/close` | admin | Close |
| GET | `/loans/{id}/schedule` | viewer | Segmented amortization (estimate) |
| POST | `/loans/{id}/payments` | member | Record EMI (debits account) |
| GET | `/loans/{id}/payments` | viewer | Payment history |
| POST | `/loans/{id}/payments/{pid}/reverse` | member | Reverse payment |
| POST | `/loans/{id}/prepayments` | member | Record prepayment (debits account) |
| POST | `/loans/{id}/prepayments/{pid}/reverse` | member | Reverse prepayment |
| POST | `/loans/{id}/rate-changes` | member | Record rate change |
| GET | `/loans/{id}/rate-changes` | viewer | Rate history |
| POST | `/loans/{id}/balance-overrides` | member | Record lender-balance override |
| GET | `/loans/{id}/balance-overrides` | viewer | Override history |

### Insurance
| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/insurance` | viewer | List (filter: status) |
| POST | `/insurance` | member | Create |
| GET | `/insurance/{id}` | viewer | Detail |
| PATCH | `/insurance/{id}` | member | Edit |
| POST | `/insurance/{id}/archive` | admin | Archive |
| POST | `/insurance/{id}/payments` | member | Record premium (debits account) |
| GET | `/insurance/{id}/payments` | viewer | Payment history |
| POST | `/insurance/{id}/payments/{pid}/reverse` | member | Reverse payment |
| GET | `/insurance/summary` | viewer | Total coverage by type + annual premium |

## 7. Frontend

```
app/(dashboard)/
  loans/page.js              # list + create
  loans/[id]/page.js         # detail: 4 tabs
  insurance/page.js          # list + create + coverage summary
  insurance/[id]/page.js     # detail + premium history
features/
  loans/
    api.js, schemas.js, hooks.js
    components/AmortizationTable.jsx   # segmented table + estimate warning
    components/LoanPaymentFields.jsx   # principal/interest/total split
  insurance/
    api.js, schemas.js, hooks.js
    components/PremiumFields.jsx       # period_from/period_to pickers
```

**Loans list:** table with name, lender, EMI amount, outstanding, status badge.
Create form: loan fields + client-side EMI preview (pure JS formula).

**Loan detail — 4 tabs:**
1. **Payments** — DataTable with principal/interest split + StatusBadge; inline
   "Record payment" form; ConfirmDialog for reversal.
2. **Prepayments** — DataTable; inline form (amount, date, account).
3. **Schedule** — `AmortizationTable` with per-segment headers, month-by-month
   rows; yellow estimate warning banner.
4. **Rate & balance** — rate-change history; "Record rate change" form; balance
   override history; "Record lender balance" form.

**Insurance list:** policy cards (name, type, provider, premium, sum assured,
status badge); coverage summary strip (total life/health cover, annual premium).
Create form with insured member checkboxes.

**Insurance detail:** policy fields + premium payment history + "Record premium"
inline form.

**Sidebar:** add "Loans & EMI" and "Insurance" links after "Transfers".

## 8. Testing

### Backend (pytest)
- **Calculator (pure):** `emi_amount` correct for standard inputs; `r=0` edge
  case; `amortize_segment` row count = tenure, final closing ≈ 0 (within ₹1);
  `principal + interest ≈ emi` per row.
- **Outstanding balance:** 3 EMI payments → decreases correctly; prepayment →
  decreases further; balance override → takes precedence; reverse payment →
  restored.
- **Rate change + schedule:** rate change mid-loan → two segments with correct
  boundaries; segment 2 opening uses calculated balance (or override).
- **Payment lifecycle:** recorded → account debited; reversed → restored;
  double-reverse rejected.
- **Loan closure:** closed loan rejects new payments.
- **Insurance payment lifecycle:** record → account debited; reverse → restored.
- **Coverage summary:** two active policies → totals correct; archived excluded.
- **Workspace isolation + role:** user B → 403; `viewer` blocked from payments.

### Frontend (Vitest)
- Loan schema: principal > 0, rate > 0, tenure > 0 required.
- Insurance schema: required fields (provider, policy_name, premium_amount,
  premium_frequency, start_date).
- `AmortizationTable` renders the estimate warning banner.
- `LoanPaymentFields` shows error when `principal + interest > total`.

## 9. Definition of Done

- Migration applies (`alembic upgrade head`).
- All backend + frontend tests pass.
- Live end-to-end: create a home loan → record two EMI payments → outstanding
  decreases and account debits correctly → record a rate change → schedule shows
  two segments → record a lender balance override → override takes precedence.
  Create a health insurance policy → record a premium payment → account debited
  → coverage summary updates.
