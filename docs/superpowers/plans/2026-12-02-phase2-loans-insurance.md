# Phase 2 — Loans & EMI + Insurance & LIC Implementation Plan

**Spec:** `docs/superpowers/specs/2026-12-02-phase2-loans-insurance-design.md`
**Branch:** phase-2-loans-insurance (work on main for now — no git)
**Pattern refs:** `backend/app/modules/expenses/` (models, service, router), `frontend/features/transfers/`

---

## Task 1: Backend — Loans models

**File:** `backend/app/modules/loans/__init__.py` (empty)
**File:** `backend/app/modules/loans/models.py`

Create SQLAlchemy models:
- `Loan` — all fields from spec §4 (UUID PK, workspace_id FK, member_id FK, lender, loan_name, loan_type enum string, reference_number, original_principal, disbursed_amount, current_rate, rate_type, tenure_months, start_date, first_emi_date, emi_due_day, emi_amount, processing_fee, outstanding_principal, status, notes, created_at, updated_at)
- `LoanRateChange` — loan_id FK, workspace_id, old_rate, new_rate, effective_date, notes, created_at
- `LoanPayment` — loan_id FK, workspace_id, account_id FK, payment_date, total_amount, principal_amount, interest_amount, status (recorded|reversed), notes, created_at
- `LoanPrepayment` — loan_id FK, workspace_id, account_id FK, payment_date, amount, status, notes, created_at
- `LoanBalanceOverride` — loan_id FK, workspace_id, effective_date, balance, source, notes, created_at

Verification: `python -c "from app.modules.loans.models import Loan"` (run from backend dir)

---

## Task 2: Backend — Insurance models

**File:** `backend/app/modules/insurance/__init__.py` (empty)
**File:** `backend/app/modules/insurance/models.py`

Create SQLAlchemy models:
- `InsurancePolicy` — all fields from spec §4 (UUID PK, workspace_id FK, member_id FK, insured_member_ids JSONB, provider, policy_name, policy_type enum string, reference_number, sum_assured, coverage_amount, premium_amount, premium_frequency, premium_due_date, start_date, end_date, nominee_name, nominee_relationship, payment_account_id FK, status, notes, created_at, updated_at)
- `PolicyPayment` — policy_id FK, workspace_id, account_id FK, payment_date, amount, period_from, period_to, status (recorded|reversed), notes, created_at

Verification: `python -c "from app.modules.insurance.models import InsurancePolicy"`

---

## Task 3: Backend — Alembic migration

**File:** `backend/migrations/versions/a1b2c3d4e5f6_phase2_loans_insurance.py`

Write migration with:
- `upgrade()`: CREATE TABLE loans, loan_rate_changes, loan_payments, loan_prepayments, loan_balance_overrides, insurance_policies, policy_payments. All with correct FK constraints and indexes on workspace_id, loan_id, policy_id.
- `downgrade()`: DROP all 7 tables in reverse order.
- `revision = "a1b2c3d4e5f6"`, `down_revision` = last migration revision (`40c8492b8ff1_phase1c_budgets.py` → `"40c8492b8ff1"`)

Verification: `cd /var/www/html/moneymgmt/backend && source .venv/bin/activate && alembic upgrade head`

---

## Task 4: Backend — Loans calculator (pure math)

**File:** `backend/app/modules/loans/calculator.py`

Implement:
- `emi_amount(principal: Decimal, annual_rate: Decimal, tenure_months: int) -> Decimal` — EMI formula from spec §5; edge case r=0 → P/n; round to 2 places
- `amortize_segment(opening_balance: Decimal, annual_rate: Decimal, emi: Decimal, months: int) -> list[dict]` — returns rows {month, opening_balance, emi, principal, interest, closing_balance}; last row absorbs rounding; pure function, no DB

No imports from app except Decimal. Pure math only.

---

## Task 5: Backend — Loans repository

**File:** `backend/app/modules/loans/repository.py`

CRUD functions (Session, workspace_id/loan_id params):
- `get_loan(db, loan_id, workspace_id) -> Loan | None`
- `list_loans(db, workspace_id, status=None) -> list[Loan]`
- `get_payment(db, payment_id, loan_id) -> LoanPayment | None`
- `list_payments(db, loan_id) -> list[LoanPayment]`
- `list_prepayments(db, loan_id) -> list[LoanPrepayment]`
- `list_rate_changes(db, loan_id) -> list[LoanRateChange]`
- `list_balance_overrides(db, loan_id) -> list[LoanBalanceOverride]`
- `latest_balance_override(db, loan_id, as_of_date) -> LoanBalanceOverride | None` — latest with effective_date ≤ as_of_date

---

## Task 6: Backend — Loans service

**File:** `backend/app/modules/loans/service.py`

Implement:
- `calc_outstanding(db, loan) -> Decimal` — per spec §5: anchor from latest override or original_principal; subtract recorded payments/prepayments after anchor_date
- `loan_schedule(db, loan) -> dict` — segmented amortization per spec §5; returns {segments, is_estimate: True, warning: "..."}
- `create_loan(db, workspace_id, data, actor_id) -> Loan` — creates loan, sets outstanding_principal=original_principal
- `update_loan(db, loan, data, actor_id) -> Loan`
- `close_loan(db, loan, actor_id) -> Loan` — sets status=closed
- `record_payment(db, loan, account, data, actor_id) -> LoanPayment` — creates LoanPayment; apply_balance_delta(-total_amount); record_audit; recalc outstanding; db.commit()
- `reverse_payment(db, loan, payment, account, actor_id)` — +total_amount delta; status=reversed; recalc; commit
- `record_prepayment(db, loan, account, data, actor_id) -> LoanPrepayment` — apply_balance_delta(-amount); recalc; commit
- `reverse_prepayment(db, loan, prepayment, account, actor_id)`
- `record_rate_change(db, loan, data, actor_id) -> LoanRateChange`
- `record_balance_override(db, loan, data, actor_id) -> LoanBalanceOverride`

Import `apply_balance_delta` from `app.modules.accounts.service`, `record_audit` from `app.modules.audit.service`.

---

## Task 7: Backend — Loans schemas

**File:** `backend/app/modules/loans/schemas.py`

Pydantic v2 models:
- `LoanCreateIn`, `LoanUpdateIn`, `LoanOut`
- `LoanPaymentCreateIn` (payment_date, total_amount, principal_amount, interest_amount, account_id, notes), `LoanPaymentOut`
- `LoanPrepaymentCreateIn` (payment_date, amount, account_id, notes), `LoanPrepaymentOut`
- `LoanRateChangeCreateIn` (old_rate, new_rate, effective_date, notes), `LoanRateChangeOut`
- `LoanBalanceOverrideCreateIn` (effective_date, balance, source, notes), `LoanBalanceOverrideOut`
- `LoanScheduleOut` (segments: list, is_estimate: bool, warning: str)

---

## Task 8: Backend — Loans router

**File:** `backend/app/modules/loans/router.py`

All 15 endpoints from spec §6 under prefix `/workspaces/{workspace_id}/loans`. Pattern: same as expenses router (require_workspace_access, get_current_user, get_db). Use `api_error(404, ...)` for not-found.

Register in `backend/app/main.py` under `/api/v1`.

---

## Task 9: Backend — Insurance repository + service + schemas + router

**Files:** `backend/app/modules/insurance/repository.py`, `service.py`, `schemas.py`, `router.py`

Repository:
- `get_policy(db, policy_id, workspace_id) -> InsurancePolicy | None`
- `list_policies(db, workspace_id, status=None) -> list[InsurancePolicy]`
- `list_policy_payments(db, policy_id) -> list[PolicyPayment]`
- `get_policy_payment(db, payment_id, policy_id) -> PolicyPayment | None`

Service:
- `create_policy(db, workspace_id, data, actor_id) -> InsurancePolicy`
- `update_policy(db, policy, data, actor_id) -> InsurancePolicy`
- `archive_policy(db, policy, actor_id) -> InsurancePolicy`
- `record_premium(db, policy, account, data, actor_id) -> PolicyPayment` — apply_balance_delta(-amount, source="insurance_premium"); record_audit; commit
- `reverse_premium(db, policy, payment, account, actor_id)`
- `coverage_summary(db, workspace_id) -> dict` — active policies grouped by type; total sum_assured per type; total annual_premium_equivalent

Schemas: `PolicyCreateIn`, `PolicyUpdateIn`, `PolicyOut`, `PolicyPaymentCreateIn` (payment_date, amount, period_from, period_to, account_id, notes), `PolicyPaymentOut`, `CoverageSummaryOut`

Router: 8 endpoints from spec §6 under `/workspaces/{workspace_id}/insurance`. Register in main.py.

---

## Task 10: Backend tests

**File:** `backend/tests/test_loans_calculator.py`

Test calculator (pure, no DB):
- `emi_amount` correct for principal=100000, rate=8.5, tenure=12
- `r=0` edge case
- `amortize_segment` row count equals tenure
- Final closing_balance ≈ 0 (within ₹1)
- `principal + interest ≈ emi` per row (within ₹1 for rounding)

**File:** `backend/tests/test_loans.py`

Integration tests (use existing conftest.py pattern with test client + DB):
- Create loan → outstanding = original_principal
- Record 3 payments → outstanding decreases correctly
- Record prepayment → outstanding decreases further
- Balance override → takes precedence over calculated
- Rate change → schedule shows 2 segments
- Reverse payment → outstanding restored
- Close loan → new payment rejected (409)
- Workspace isolation: user B gets 403

**File:** `backend/tests/test_insurance.py`

- Create policy → list shows it
- Record premium → account debited
- Reverse premium → account restored
- Coverage summary: 2 active policies → correct totals; archived excluded
- Workspace isolation

Verification: `cd /var/www/html/moneymgmt/backend && source .venv/bin/activate && python -m pytest tests/test_loans_calculator.py tests/test_loans.py tests/test_insurance.py -v`

---

## Task 11: Frontend — Loans feature files

**Files:**
- `frontend/features/loans/api.js` — CRUD + payment/prepayment/rate-change/schedule/balance-override fetchers
- `frontend/features/loans/schemas.js` — Zod: loan (principal>0, rate>0, tenure>0 required), payment, prepayment, rate-change, balance-override
- `frontend/features/loans/hooks.js` — useLoans, useLoan, useCreateLoan, useUpdateLoan, useRecordPayment, useReversePayment, useRecordPrepayment, useReversePrepayment, useRecordRateChange, useLoanSchedule, useRecordBalanceOverride
- `frontend/features/loans/components/AmortizationTable.jsx` — renders segmented schedule; yellow estimate warning banner at top; per-segment header; columns: Month, Opening, EMI, Principal, Interest, Closing
- `frontend/features/loans/components/LoanPaymentFields.jsx` — principal/interest/total split inputs; shows validation error when principal+interest > total
- `frontend/features/loans/schemas.test.js` — Vitest: loan schema rejects principal=0; payment schema flags p+i>total

---

## Task 12: Frontend — Insurance feature files

**Files:**
- `frontend/features/insurance/api.js` — CRUD + payment fetchers + coverage summary
- `frontend/features/insurance/schemas.js` — Zod: policy (provider, policy_name, premium_amount, premium_frequency, start_date required); payment
- `frontend/features/insurance/hooks.js` — usePolicies, usePolicy, useCreatePolicy, useUpdatePolicy, useRecordPremium, useReversePremium, useCoverageSummary
- `frontend/features/insurance/components/PremiumFields.jsx` — period_from/period_to date pickers with label "Period covered"
- `frontend/features/insurance/schemas.test.js` — Vitest: policy schema rejects missing required fields

---

## Task 13: Frontend — Loans pages

**File:** `frontend/app/(dashboard)/loans/page.js`

Loans list page:
- Table: Loan Name, Lender, Type, EMI Amount, Outstanding, Status badge
- "Add Loan" button opens create form modal/panel
- Create form: all loan fields; client-side EMI preview using same formula as calculator (pure JS)
- Filter by status (active/closed/all)

**File:** `frontend/app/(dashboard)/loans/[id]/page.js`

Loan detail page with 4 tabs (use same Tab component pattern as other detail pages):
1. **Payments** — DataTable (date, total, principal, interest, account, status badge); "Record Payment" inline form using LoanPaymentFields; Confirm dialog for reversal
2. **Prepayments** — DataTable (date, amount, account, status); inline form
3. **Schedule** — AmortizationTable component; shows estimate warning
4. **Rate & Balance** — rate-change history table; "Record Rate Change" form; balance-override history; "Record Lender Balance" form

---

## Task 14: Frontend — Insurance pages

**File:** `frontend/app/(dashboard)/insurance/page.js`

Insurance list page:
- Policy cards: name, type badge, provider, premium (amount + frequency), sum assured, status badge
- Coverage summary strip at top: total life cover, total health cover, annual premium equivalent
- "Add Policy" button opens create form; insured member checkboxes (multi-select from family members)

**File:** `frontend/app/(dashboard)/insurance/[id]/page.js`

Insurance detail page:
- Policy fields summary section
- Premium payment history DataTable (date, amount, period, account, status)
- "Record Premium" inline form using PremiumFields component; reversal confirm dialog

---

## Task 15: Frontend — Sidebar active-link routing

**File:** `frontend/app/(dashboard)/layout.js`

Replace static `<span>` nav items with active-link `<Link>` elements. Map each NAV label to its path:
- Dashboard → /dashboard
- Income → /income
- Expenses → /expenses
- Budgets → /budgets
- Accounts → /accounts
- Transfers → /transfers
- Loans & EMI → /loans
- Insurance & LIC → /insurance
- Family Members → /family
- Reports → /reports
- Settings → /settings
- Other items (Investments, Mutual Funds, etc.) → keep as `<span>` (not built yet)

Apply `font-semibold bg-neutral-100` class when `pathname` starts with the route.

---

## Task 16: Frontend tests

Run vitest to verify schemas tests pass:

```
cd /var/www/html/moneymgmt/frontend && npm test -- features/loans/schemas.test.js features/insurance/schemas.test.js
```

---

## Definition of Done

- [ ] `alembic upgrade head` applies cleanly
- [ ] All backend pytest tests pass
- [ ] All frontend vitest schema tests pass
- [ ] Sidebar shows active link for /loans and /insurance
- [ ] (Manual smoke): Create home loan → record payment → outstanding decreases → account balance debits correctly
