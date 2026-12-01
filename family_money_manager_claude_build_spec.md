# Family Money Manager --- Claude CLI Build Specification

## 1. Project Goal

Build a production-minded, responsive web application called **Family
Money Manager** for individuals and families in India.

The application must help users manage:

-   Salary and other income
-   Daily, household and family expenses
-   Monthly budgets and cash flow
-   Bank accounts and cash balances
-   Loans, EMIs and repayment schedules
-   LIC and other insurance policies
-   Mutual funds, SIPs and investment transactions
-   Other investments such as FD, RD, PPF, EPF, NPS, stocks and gold
-   Savings goals and emergency funds
-   Financial documents and reminders
-   Net worth and financial reports

The main user question the application should answer is:

> How much money came in, where did it go, what payments are due, how
> much have I saved/invested, and how much can I safely spend until my
> next income?

Build this as a **modular monolith**, not microservices. Start with a
reliable MVP and keep module boundaries clean so the product can grow
into a multi-family SaaS application.

## 2. Mandatory Technology Decisions

**Do not use TypeScript anywhere in this project. Use JavaScript only
for the frontend.**

### Frontend

-   Next.js using the App Router
-   React with JavaScript (`.js` and `.jsx` files only)
-   Tailwind CSS
-   shadcn/ui components where practical, using JavaScript-compatible
    setup
-   React Hook Form
-   Zod for form validation
-   TanStack Query for server/API state
-   Zustand only for small client-side state where needed
-   Recharts for charts
-   Lucide React icons
-   Responsive, mobile-first PWA-ready interface

Do not create `.ts` or `.tsx` files. Do not add TypeScript,
`tsconfig.json`, TypeScript types, or TypeScript dependencies.

### Backend

-   Python 3
-   FastAPI
-   SQLAlchemy 2.x
-   Alembic migrations
-   Pydantic schemas
-   PostgreSQL
-   Redis
-   Celery for background tasks and scheduled reminders
-   Pytest

### Infrastructure

-   Docker and Docker Compose
-   Nginx for production reverse proxy
-   Private S3-compatible object storage for uploaded documents (local
    MinIO can be used for development)
-   Environment-based configuration
-   GitHub Actions-ready test/build commands

Use supported, mutually compatible stable package versions. Pin
dependencies appropriately. Do not introduce microservices, Kafka or
Kubernetes for the initial version.

## 3. Product Principles

1.  The application is for Indian users initially; default currency is
    INR (₹), date format is DD-MM-YYYY and timezone is configurable with
    `Asia/Kolkata` as the default.
2.  A user can begin with a personal workspace and optionally create a
    family workspace.
3.  Every financial record must belong to a workspace and, where
    relevant, identify the member it belongs to.
4.  Use clear terminology understandable to non-accountants.
5.  Every module must support create, view, edit, update, search, filter
    and archive. Permanent deletion should be restricted for posted
    financial transactions.
6.  Maintain audit history for important changes.
7.  Do not fabricate live bank balances, NAVs, stock prices, policy
    values or loan balances. Manual entry and clearly labelled imports
    are acceptable in the MVP.
8.  Make all financial calculations deterministic, testable and
    explainable.
9.  AI must never invent financial data or execute transactions. AI
    features are read-only explanations based on authorized application
    data.
10. Build accessible forms, useful empty states, loading states,
    validation messages and error states.

## 4. User Roles and Workspace Access

### Roles

-   Workspace Owner: full control of workspace, members, settings and
    records.
-   Administrator: manage members and shared financial records, subject
    to permissions.
-   Member: create and manage permitted personal records and view
    permitted shared records.
-   Viewer: read-only access to records explicitly shared with them.

### Workspace model

Support: - Personal workspace - Family workspace - Multiple workspaces
per user in the future

A workspace must have a unique ID. All workspace-owned database records
must be scoped by `workspace_id`. Enforce workspace access in backend
services, not only in the frontend.

Family members can be: - Self - Spouse - Child - Parent - Other

Allow records to be marked as: - Personal - Shared/family

Do not assume that every family member can see every financial record.
Apply explicit permissions.

## 5. Main Navigation and Screens

Create a clean dashboard layout with a left sidebar on desktop and a
mobile navigation pattern.

### Main navigation

1.  Dashboard
2.  Income
3.  Expenses
4.  Budgets
5.  Accounts
6.  Loans & EMI
7.  Insurance & LIC
8.  Investments
9.  Mutual Funds & SIP
10. Savings Goals
11. Net Worth
12. Calendar & Reminders
13. Reports
14. Documents
15. Family Members
16. Settings

Add a prominent **Add Transaction** action available from the dashboard
and relevant screens.

## 6. Dashboard

Create a useful monthly dashboard with a month selector and workspace
selector.

### Summary cards

-   Total income received
-   Total expenses
-   Total EMI paid / due
-   Bills and premiums due
-   Investments contributed
-   Savings contributions
-   Current account balances (based only on recorded
    balances/transactions)
-   Safe-to-spend estimate

### Dashboard sections

-   Income vs expenses chart
-   Expense category breakdown
-   Budget utilization
-   Upcoming EMI, policy premium, SIP and bill reminders
-   Recent transactions
-   Savings goal progress
-   Investment portfolio summary
-   Assets, liabilities and net worth trend

### Safe-to-spend calculation

Display the calculation and its assumptions. A suggested calculation is:

`Available recorded cash + expected income before next income date - unpaid committed expenses - planned savings/investment contributions - user-defined reserve`

Do not subtract a payment twice if it has already been recorded as paid.
Clearly distinguish: - Account balance - Available cash estimate -
Safe-to-spend estimate

If required data is missing, show "Add your account balance and upcoming
commitments to calculate" rather than presenting a misleading number.

## 7. Income Module

Support: - Salary - Bonus - Business income - Freelance income - Rental
income - Interest income - Other income

Fields: - Workspace - Received by member - Income source/name - Income
type - Amount - Currency - Expected date - Received date - Frequency
(one-time, weekly, monthly, yearly) - Account credited to - Status
(expected, received, cancelled) - Notes - Attachments

Features: - Add/edit income source - Record received income - Recurring
income setup - Monthly and yearly income history - Filters by member,
source, type and date

## 8. Expenses Module

Support daily, personal, household and family expenses.

Default categories should include: - Grocery - Food and dining - Rent -
Electricity - Water - Gas - Mobile and internet - Fuel - Transport -
Medical - Education - School fees - Shopping - Entertainment - Travel -
Household maintenance - Personal care - Donations - Other

Expense fields: - Workspace - Paid by member - Expense
beneficiary/member (optional) - Category and optional subcategory -
Amount - Expense date - Payment account/method - Merchant/payee -
Description - Personal/shared flag - Recurring flag - Status (planned,
paid, cancelled) - Receipt/document attachment - Notes

Features: - Quick-add expense with minimal fields - Full expense form -
Split expense between family members - Search and filter - Edit with
audit history - Monthly category totals - CSV import/export - Receipt
upload

A split expense must not be counted twice in workspace totals. Define
and test a consistent model for the original expense and member
allocations.

## 9. Budget Module

Allow monthly, quarterly and yearly budgets.

Features: - Overall budget - Category budgets - Optional member-specific
budgets - Actual vs planned spending - Remaining budget - Percentage
used - Alert thresholds (for example 70%, 90%, 100%) - Carry-forward
setting, disabled by default - Budget history

Show clear statuses: - Within budget - Near limit - Over budget

Do not treat a budget allocation as an actual expense.

## 10. Accounts Module

Support: - Savings bank account - Salary account - Current account -
Cash wallet - Fixed deposit account reference - Credit card account
(liability) - Other account

Fields: - Account name - Institution - Account type - Owner/member -
Currency - Opening balance - Current recorded balance - Optional masked
account identifier (never store internet banking credentials) -
Active/closed status - Notes

Features: - Manual balance update with effective date - Account
transaction history - Transfer between accounts -
Reconciliation/adjustment entries - Account balance history

A transfer between two accounts must not be counted as income or
expense. Use a transaction-safe transfer operation that creates linked
debit and credit entries.

Never store bank passwords, UPI PINs, card CVVs, full card credentials
or internet banking credentials.

## 11. Loans & EMI Module

Support: - Home loan - Car loan - Personal loan - Education loan - Gold
loan - Two-wheeler loan - Other loan

Loan details: - Workspace and borrower/member - Lender - Loan
name/type - Masked loan account/reference number - Original principal -
Disbursed amount - Interest rate - Rate type (fixed/floating) - Tenure
in months - Start date - First EMI date - EMI due day - EMI amount -
Processing fee - Current outstanding principal - Loan status - Notes and
documents

Features: - EMI calculator - Amortization schedule - Principal/interest
breakup - EMI payment history - Record EMI payment - Extra
principal/prepayment record - Interest-rate change history with
effective date - Outstanding balance update - Upcoming EMI reminders -
Loan closure - Loan summary and reports

Calculation rules: - Use Python `Decimal`, not binary floating-point. -
Clearly label calculated amortization as an estimate. - Actual lender
statements and user-entered balances take precedence. - Support
irregular payments and rate changes as recorded events; do not silently
rewrite historical payments. - Add unit tests for EMI, interest,
principal, rounding and early repayment.

## 12. Insurance & LIC Module

Support: - LIC policies - Other life insurance - Term insurance - Health
insurance - Vehicle insurance - Home insurance - Personal accident
insurance - ULIP and endowment policies - Other policies

Policy details: - Provider/company - Policy name/type - Masked policy
number - Policyholder/member - Insured member(s) - Sum
assured/coverage - Premium amount - Premium frequency - Premium due
date - Policy start date - Policy end/maturity date - Nominee name and
relationship (only necessary details) - Payment account - Policy
status - Notes

Features: - Premium schedule - Record premium payment - Premium payment
history - Renewal and maturity reminders - Upload policy PDF and
receipts - Update policy details - Archive expired/surrendered
policies - Policy list and coverage summary

Do not present sum assured as an investment's current market value. Keep
insurance coverage separate from asset valuation.

## 13. Mutual Funds & SIP Module

Support manual portfolio tracking in the MVP.

Entities and details: - AMC - Scheme/fund name - Scheme category - Plan
(Direct/Regular) - Option (Growth/IDCW) - Folio number (mask in UI) -
Owner/member - Registrar/source if known - Investment account/platform -
Notes

Transactions: - Purchase - SIP purchase - Additional purchase -
Redemption - Switch in - Switch out - Dividend/IDCW, where applicable -
Fees/taxes where recorded

Transaction fields: - Date - Amount - Units - NAV - Transaction type -
Folio/fund - Reference number (optional) - Notes

SIP details: - Fund - SIP amount - Frequency - SIP date - Start date -
End date (optional) - Bank/account reference (no credentials) - Status
(active, paused, stopped) - Step-up settings - Reminder preference

Features: - Add/edit fund and folio - Record transactions - Import
transaction statement CSV - Holdings and units calculation from
transactions - Manual latest NAV entry initially, with NAV date and
source - Current value = units multiplied by latest recorded NAV -
Invested amount and realized/unrealized gain/loss - XIRR where
transaction data is sufficient - SIP schedule and reminders - Portfolio
allocation by category and fund - Export portfolio

Do not claim that manually entered NAVs are live. Show the last updated
date and source. Do not infer individual folio holdings from a public
NAV feed.

## 14. Other Investments Module

Support: - Fixed deposits (FD) - Recurring deposits (RD) - PPF - EPF -
NPS - Stocks - Bonds - Gold - Sovereign Gold Bonds - NSC and post-office
schemes - Real estate - Other assets/investments

Common fields: - Investment type - Institution/platform - Owner/member -
Account/reference (masked) - Purchase/contribution date - Amount
invested/contributed - Current value (manual or imported) - Valuation
date - Maturity date - Interest/return rate if applicable - Nominee
(optional) - Status - Documents - Notes

Maintain transactions/contributions separately from current valuation.
Do not treat a valuation update as a new investment contribution.

## 15. Savings Goals

Support: - Emergency fund - Child education - Home purchase - Vehicle -
Vacation - Retirement - Custom goals

Fields: - Goal name - Owner/member or family - Target amount - Target
date - Current starting amount - Priority - Linked accounts/investments
(optional) - Monthly contribution target - Status - Notes

Features: - Add contributions - Track progress - Calculate required
monthly contribution - Estimate completion date based on user-entered
assumptions - Goal history

Avoid double-counting linked investments as both a new asset and a
separate additional goal asset. Goals are targets; they are not assets
by themselves.

## 16. Net Worth Module

Calculate:

`Net Worth = Total Assets - Total Liabilities`

Potential assets: - Bank balances - Cash - Mutual fund holdings -
Stocks - Deposits - PPF/EPF/NPS values - Gold and other recorded
assets - Real estate valuations

Liabilities: - Outstanding loan principal - Credit card outstanding -
Other recorded debts

Important: - Insurance coverage is not automatically an asset. - Loan
original principal is not the current liability; use outstanding
principal. - SIP contributions are already represented in investment
holdings and must not be counted again as a separate asset. - Store
dated valuation snapshots so users can view historical net worth. -
Clearly mark manually estimated values.

## 17. Bills, Calendar and Reminders

Support reminders for: - Loan EMI - LIC/insurance premiums - SIP dates -
Credit card payment - Rent - Electricity and utility bills - School
fees - FD maturity - Policy maturity - Custom reminders

Features: - Calendar view - Upcoming and overdue list - Reminder lead
time settings - In-app notifications - Email notification adapter
(optional for MVP) - Mark paid/completed - Link reminder to the relevant
financial record

Use Celery beat or an equivalent scheduler for recurring jobs. Ensure
jobs are idempotent so a reminder is not duplicated.

## 18. Reports

Provide filters for month, quarter, year, custom date range, member and
workspace.

Reports: - Income vs expenses - Category-wise expenses - Member-wise
expenses - Budget vs actual - Cash flow - Salary-to-salary summary -
Loan outstanding and EMI paid - Interest vs principal paid - Insurance
premium calendar and history - Mutual fund portfolio and returns -
Investment contributions - Savings goal progress - Asset and liability
summary - Net worth trend - Annual financial summary

Allow CSV export initially. Make all report totals traceable to
underlying records.

## 19. Documents

Allow private uploads linked to: - Loan - Insurance policy - Mutual
fund/folio - Investment - Expense receipt - Bank account - Other
financial record

Features: - Upload - Preview supported file types - Download -
Replace/version - Archive - Delete subject to retention rules

Security: - Validate file type, extension and size. - Store files
privately, not in a public web directory. - Use short-lived signed
download URLs. - Check workspace permissions before every
upload/download. - Do not expose storage keys or public bucket URLs.

## 20. AI Money Assistant --- Later Phase

Do not make AI a dependency for core financial operations.

Later add a read-only assistant that can answer questions such as: - How
much did I spend on groceries this month? - Compare this month with last
month. - Which categories exceeded budget? - What EMIs and premiums are
due next month? - What is my current recorded net worth? - Summarize my
investment contributions.

Rules: - Retrieve only records the signed-in user is authorized to
access. - Use backend-calculated totals, not LLM arithmetic. - Show the
date range and records/aggregates used. - Do not invent missing
information. - Do not give personalized regulated investment
recommendations. - Never initiate payments, trades, redemptions or
policy changes.

## 21. Database Design Requirements

Use PostgreSQL and SQLAlchemy models. Create Alembic migrations.

All workspace-owned tables should include: - `id` (UUID) -
`workspace_id` - `created_at` - `updated_at` - `created_by` where
relevant - `updated_by` where relevant - `status` where relevant

Use foreign keys, indexes, unique constraints and check constraints.

Suggested core tables:

### Identity and workspace

-   users
-   user_sessions
-   workspaces
-   workspace_members
-   workspace_invitations
-   roles
-   permissions

### Financial records

-   accounts
-   account_balance_snapshots
-   account_transactions
-   transfers
-   income_sources
-   income_transactions
-   expense_categories
-   expenses
-   expense_allocations
-   budgets
-   budget_categories

### Loans and insurance

-   loans
-   loan_rate_changes
-   loan_schedules
-   loan_payments
-   loan_prepayments
-   insurance_policies
-   policy_premium_schedules
-   policy_payments

### Investments

-   investment_products
-   investment_accounts
-   mutual_funds
-   mf_folios
-   mf_transactions
-   mf_nav_history
-   sips
-   other_investments
-   investment_transactions
-   investment_valuations

### Planning and supporting data

-   savings_goals
-   goal_contributions
-   bills
-   reminders
-   notifications
-   documents
-   document_links
-   financial_snapshots
-   audit_logs

You may refine table names and relationships as implementation proceeds.
Avoid one generic table for every financial domain if it creates weak
validation or confusing relationships.

### Money and transaction integrity

-   Use `NUMERIC(18,2)` or a suitable higher precision for money.
-   Use sufficient precision for units and NAV values.
-   Use `Decimal` in Python calculations.
-   Use database transactions for multi-row financial operations.
-   Use idempotency keys for import and payment-recording operations
    where appropriate.
-   Posted financial transactions should not be silently overwritten or
    hard-deleted. Provide reversal/correction workflows.
-   Keep an audit log of who changed important records, when, and what
    changed. Do not store passwords, tokens or unnecessary sensitive
    values in audit logs.

## 22. Backend Module Structure

Use domain-oriented modules. Each module owns its routes, schemas,
models, repository, service, permissions and tests.

Suggested structure:

``` text
backend/
  app/
    main.py
    core/
      config.py
      database.py
      security.py
      permissions.py
      logging.py
      exceptions.py
    shared/
      enums/
      utils/
      events/
      pagination.py
    modules/
      auth/
      users/
      workspaces/
      family/
      accounts/
      income/
      expenses/
      budgets/
      loans/
      insurance/
      mutual_funds/
      investments/
      savings_goals/
      net_worth/
      bills/
      reports/
      documents/
      notifications/
      audit/
      ai_assistant/
    workers/
      celery_app.py
      reminder_tasks.py
      report_tasks.py
  migrations/
  tests/
  requirements.txt
  Dockerfile
```

Example module structure:

``` text
modules/loans/
  router.py
  schemas.py
  models.py
  repository.py
  service.py
  calculations.py
  permissions.py
  events.py
  tests/
```

Keep routes thin. Routes validate input and call services. Services
implement business rules. Repositories handle database access.
Calculation functions should be pure where possible and independently
tested.

## 23. Frontend Structure --- JavaScript Only

Use `.js` and `.jsx` files only.

``` text
frontend/
  app/
    (auth)/
      login/
      register/
      forgot-password/
    (dashboard)/
      layout.js
      dashboard/
      income/
      expenses/
      budgets/
      accounts/
      loans/
      insurance/
      investments/
      mutual-funds/
      savings-goals/
      net-worth/
      calendar/
      reports/
      documents/
      family/
      settings/
  components/
    ui/
    layout/
    common/
    charts/
    forms/
  features/
    dashboard/
    income/
    expenses/
    budgets/
    accounts/
    loans/
    insurance/
    investments/
    mutual-funds/
    savings-goals/
    reports/
  lib/
    api-client.js
    auth.js
    utils.js
    constants.js
  hooks/
  providers/
  styles/
```

Each feature should contain its own components, hooks, API functions,
validation schemas and JavaScript data helpers. Do not put all API calls
in page components.

## 24. API Conventions

Use REST APIs under `/api/v1`.

Examples: - `GET /api/v1/dashboard/summary` - `GET /api/v1/expenses` -
`POST /api/v1/expenses` - `GET /api/v1/expenses/{id}` -
`PATCH /api/v1/expenses/{id}` - `POST /api/v1/expenses/{id}/reverse` -
`GET /api/v1/loans` - `POST /api/v1/loans` -
`GET /api/v1/loans/{id}/schedule` - `POST /api/v1/loans/{id}/payments` -
`GET /api/v1/insurance/policies` - `POST /api/v1/insurance/policies` -
`GET /api/v1/investments/portfolio` - `GET /api/v1/reports/net-worth`

Conventions: - Consistent response and error structure - Pagination for
lists - Server-side filtering and sorting - Validation on every write -
Workspace authorization on every request - API documentation through
FastAPI OpenAPI - Never trust a `workspace_id` supplied by the browser
without checking membership and permission

## 25. UI/UX Requirements

Design a professional, calm financial dashboard. Avoid an overly complex
accounting look.

Visual direction: - Clean modern SaaS interface - Light theme initially,
with dark mode-ready tokens - White/neutral surfaces - Clear typography
and spacing - Green for positive/savings, red for overspending/negative,
amber for warnings - Consistent cards, tables, dialogs, drawers and
forms - Responsive desktop, tablet and mobile layouts - INR formatting
using Indian number grouping (for example ₹1,25,000) - Accessible labels
and keyboard navigation

Every module needs: - List page with search/filter/sort - Add form -
Edit form - Details page/drawer - Empty state with call to action -
Loading state - Error state - Confirmation for destructive actions -
Pagination where needed

Use realistic demo data only in development/demo mode and label it
clearly. Do not mix demo data with real user records.

## 26. Testing Requirements

Backend: - Pytest - Unit tests for financial calculations - Service
tests - API tests - Workspace isolation and authorization tests -
Transaction rollback tests - Import idempotency tests

Frontend: - Vitest and React Testing Library - Form validation tests -
Component tests - Playwright end-to-end tests for key flows

Critical end-to-end flows: 1. Register, create a personal workspace and
sign in. 2. Create a family workspace and invite a member. 3. Add salary
and record receipt. 4. Add expense and verify dashboard/category totals.
5. Create a budget and verify utilization. 6. Add a loan and verify EMI
schedule. 7. Record EMI payment and verify outstanding balance/history.
8. Add LIC policy and premium reminder. 9. Add mutual fund, SIP and
transactions; verify units and valuation. 10. Add a savings goal and
contribution. 11. Verify net worth does not double-count transactions.
12. Verify one workspace cannot access another workspace's data. 13.
Upload a document and verify private access. 14. Export a report.

## 27. Delivery Phases

Do not attempt to build every module in one unreviewed generation pass.

### Phase 0 --- Foundation

-   Repository structure
-   Docker Compose
-   PostgreSQL and Redis
-   FastAPI setup
-   Next.js JavaScript-only setup
-   Environment configuration
-   Logging and error handling
-   Database migrations
-   Authentication
-   Workspace and permissions
-   CI test commands

### Phase 1 --- Core money management

-   Dashboard shell
-   Family members
-   Accounts
-   Income
-   Expenses
-   Categories
-   Transfers
-   Budgets
-   Basic cash flow report

### Phase 2 --- Loans and insurance

-   Loans
-   EMI calculations and schedule
-   EMI payments and prepayments
-   LIC and insurance policies
-   Premium schedules and reminders

### Phase 3 --- Investments and savings

-   Mutual funds and folios
-   MF transactions and manual NAV history
-   SIP tracking
-   Other investments
-   Savings goals
-   Net worth

### Phase 4 --- Reports and documents

-   Financial calendar
-   Notifications
-   Document storage
-   CSV import/export
-   Advanced reports
-   Audit history screens

### Phase 5 --- Intelligence and SaaS readiness

-   Read-only AI assistant
-   Spending insights
-   Forecasting
-   Subscription plans and usage limits
-   Admin/operations dashboard
-   Optional integrations

At the end of every phase: - Run migrations. - Run backend and frontend
tests. - Fix errors. - Update README. - Provide a concise implementation
report. - Do not claim a feature is complete unless it works end-to-end.

## 28. Claude CLI Instructions

Act as a senior full-stack architect and engineer.

Before writing code: 1. Inspect the existing repository and identify
whether it is empty or contains an existing application. 2. Do not
overwrite existing work without understanding it. 3. Create
`PROJECT_PLAN.md` with implementation phases and task checklists. 4.
Create `ARCHITECTURE.md` documenting module boundaries, data ownership,
authentication, authorization and financial data rules. 5. Create
`.env.example` with placeholders only. Never commit secrets. 6. Confirm
that frontend files use JavaScript/JSX only.

Implementation rules: - Work phase by phase, starting with Phase 0. -
Implement working features, not just static screens. - Keep UI
components reusable and feature modules independent. - Use database
migrations; do not rely on automatic production table creation. - Add
tests alongside business logic. - Validate all inputs on the backend. -
Enforce workspace-level authorization in every data-access path. - Use
safe transactions for financial operations. - Never expose sensitive
policy/account information in logs. - Do not use fake API responses in
production paths. - Do not add TypeScript. - Do not add microservices or
unnecessary infrastructure. - Do not implement bank connectivity or
automatic trading/payment functionality in the MVP. - Ask before making
destructive changes to an existing repository. - If a requirement is
ambiguous, document the assumption in `PROJECT_PLAN.md` rather than
silently inventing financial rules.

### First execution task

Implement **Phase 0 only**: 1. Inspect repository. 2. Create project
plan and architecture documents. 3. Set up JavaScript-only Next.js
frontend. 4. Set up FastAPI backend. 5. Set up PostgreSQL, Redis and
Docker Compose. 6. Configure environment variables and health checks. 7.
Set up Alembic. 8. Implement authentication foundation and workspace
data model. 9. Add basic tests. 10. Document exact commands to run
locally.

At completion, report: - Files/folders created - Dependencies
installed - Environment variables required - Database migration
commands - How to start frontend, backend, worker and dependencies -
Tests executed and their results - Known limitations and next Phase 1
tasks

Do not start Phase 1 until Phase 0 is running and verified.
