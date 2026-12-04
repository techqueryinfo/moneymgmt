# Phase 4 — Calendar & Reminders Design

**Date:** 2026-12-04
**Status:** Approved
**Branch:** phase-4-calendar-reminders-reports
**Builds on:** Phase 0–3 (all modules).

## 1. Context

Phases 1–3 built all money movement and investment tracking. Phase 4 adds a
Calendar & Reminders view that surfaces upcoming financial obligations and
milestones derived from existing data — no new tables, no scheduler. Users
see EMI due dates, insurance premium dates, SIP installment dates, savings
goal target dates, and investment maturity dates in one unified list grouped
by month.

## 2. Key Decisions

- **No new tables.** All events are computed on-the-fly from active records
  in existing tables. Consistent with the net worth endpoint pattern.
- **No scheduler.** No Celery or background jobs. The `/calendar/events`
  endpoint computes the horizon at request time using `dateutil.relativedelta`.
- **No user-created reminders.** Phase 4 is read-only: auto-derived events
  only. Custom reminders deferred.
- **Monthly recurrence logic:** For recurring events (EMI, insurance premium,
  SIP), generate one event per month from today through the horizon. If the
  due day has not yet passed this month, the first event is this month;
  otherwise it starts next month.
- **Null due day = skip.** Records with `emi_due_day`, `premium_due_date`,
  or `sip_date` = null generate no events.

## 3. Module & Scope

```
backend/app/modules/calendar/
  __init__.py
  service.py     # upcoming_events() — pure computation, no DB writes
  router.py      # single GET endpoint
```

No new models. No migration needed.

**Out of scope:** custom reminders, push notifications, email alerts,
recurring goal contributions scheduling, full monthly grid UI.

## 4. Event Shape

Each event in the response:

```python
{
  "event_type": "emi_due" | "insurance_premium" | "sip_installment"
              | "goal_target" | "investment_maturity",
  "source_id":  uuid,       # loan_id, policy_id, sip_id, goal_id, investment_id
  "name":       str,        # human-readable name of the source record
  "due_date":   date,
  "days_until": int,        # (due_date − today).days; negative = overdue
  "amount":     Decimal | None,
  "currency":   "INR"
}
```

## 5. Computation Logic

**Service:** `calendar/service.py::upcoming_events(db, workspace_id, months, event_type) -> list[dict]`

```
horizon = date.today() + relativedelta(months=months)

For each active Loan with emi_due_day not null:
  For each month M from this_month to horizon_month:
    due = date(M.year, M.month, emi_due_day)  # clamp to month-end if needed
    if due >= today: add emi_due event

For each active InsurancePolicy with premium_due_date not null:
  same monthly recurrence → insurance_premium event

For each active SIP with sip_date not null:
  same monthly recurrence → sip_installment event

For each active SavingsGoal with target_date <= horizon:
  add one goal_target event

For each Investment with status=active and maturity_date not null and maturity_date <= horizon:
  add one investment_maturity event

Sort all events by due_date asc.
If event_type filter provided, return only matching events.
```

**Day clamping:** if `emi_due_day=31` and the month has 28 days, use the last
day of that month (`calendar.monthrange`).

## 6. API Endpoint

Prefix: `/api/v1/workspaces/{workspace_id}/calendar`

| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/events` | viewer | Upcoming events for next N months |

**Query params:**
- `months: int = 3` — horizon in months (1–12, default 3)
- `event_type: str | None` — optional filter

**Response:**
```json
{
  "events": [ ...sorted by due_date asc... ],
  "generated_at": "2026-12-04T10:00:00Z"
}
```

## 7. Frontend

```
app/(dashboard)/calendar/page.js

features/calendar/
  api.js      # fetchEvents(ws, months, eventType)
  hooks.js    # useCalendarEvents(ws, params)
```

**Page layout:**
- Filter bar: All | EMI | Insurance | SIP | Goals | Maturity
- Events grouped by month heading (e.g. "December 2026")
- Each event row: type badge + name | due date | amount | days pill

**Days pill styling:**
- `days_until > 7`: neutral grey — "in N days"
- `days_until 1–7`: amber — "in N days"
- `days_until = 0`: green — "today"
- `days_until < 0`: red — "N days overdue"

**Event type badge colors:**
| Type | Color |
|---|---|
| `emi_due` | blue |
| `insurance_premium` | purple |
| `sip_installment` | green |
| `goal_target` | orange |
| `investment_maturity` | teal |

**Sidebar:** activate `Calendar & Reminders` → `/calendar`

## 8. Testing

### Backend (pytest)
- Loan with `emi_due_day=5` → one event per month within horizon on the 5th
- Loan with `emi_due_day=null` → no events
- Insurance policy with `premium_due_date=15` → monthly events within horizon
- Active SIP with `sip_date=1` → monthly events within horizon
- Paused/stopped SIP → no events
- Goal with `target_date` within horizon → one `goal_target` event
- Goal with `target_date` beyond horizon → excluded
- Investment with `maturity_date` within horizon → one `investment_maturity` event
- `event_type` filter → only matching events returned
- Closed/inactive records → excluded
- Workspace isolation: user B → 403

### Frontend (Vitest)
- `fetchEvents` builds correct URL with query params
- Overdue event (days_until < 0) identified correctly

## 9. Definition of Done

- No migration needed.
- All backend + frontend tests pass.
- Live end-to-end: create an active loan with `emi_due_day=15` → calendar
  shows monthly EMI events on the 15th. Create an active insurance policy
  with `premium_due_date=1` → shows premium events. Filter to "EMI only" →
  insurance events hidden.
