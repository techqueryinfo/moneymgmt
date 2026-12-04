from datetime import date
from dateutil.relativedelta import relativedelta


def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _account(client, ws):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": "Bank", "account_type": "savings",
                             "opening_balance": "100000.00"}).json()["id"]


def _events(client, ws, **params):
    q = "&".join(f"{k}={v}" for k, v in params.items())
    url = f"/api/v1/workspaces/{ws}/calendar/events"
    if q:
        url += f"?{q}"
    return client.get(url)


def test_loan_emi_generates_monthly_events(client):
    _register_login(client, "cal1@e.com")
    ws = _ws(client)
    client.post(f"/api/v1/workspaces/{ws}/loans", json={
        "lender": "HDFC", "loan_name": "Home Loan",
        "loan_type": "home", "original_principal": "1000000.00",
        "current_rate": "8.5", "rate_type": "floating",
        "tenure_months": 240, "start_date": "2026-01-01",
        "emi_due_day": 5, "emi_amount": "8700.00",
    })

    r = _events(client, ws, months=3)
    assert r.status_code == 200
    events = r.json()["events"]
    emi_events = [e for e in events if e["event_type"] == "emi_due"]
    assert len(emi_events) >= 1
    for e in emi_events:
        assert e["name"] == "Home Loan"
        assert e["due_date"].endswith("-05") or int(e["due_date"].split("-")[2]) == 5


def test_loan_without_emi_due_day_no_events(client):
    _register_login(client, "cal2@e.com")
    ws = _ws(client)
    client.post(f"/api/v1/workspaces/{ws}/loans", json={
        "lender": "HDFC", "loan_name": "Personal Loan",
        "loan_type": "personal", "original_principal": "50000.00",
        "current_rate": "12.0", "rate_type": "fixed",
        "tenure_months": 24, "start_date": "2026-01-01",
        # no emi_due_day
    })

    r = _events(client, ws)
    events = [e for e in r.json()["events"] if e["event_type"] == "emi_due"]
    assert len(events) == 0


def test_insurance_premium_generates_monthly_events(client):
    _register_login(client, "cal3@e.com")
    ws = _ws(client)
    client.post(f"/api/v1/workspaces/{ws}/insurance", json={
        "provider": "LIC", "policy_name": "Jeevan Anand",
        "policy_type": "lic", "premium_amount": "12000.00",
        "premium_frequency": "yearly", "start_date": "2026-01-01",
        "sum_assured": "1000000.00", "premium_due_date": 15,
    })

    r = _events(client, ws, months=3)
    events = [e for e in r.json()["events"] if e["event_type"] == "insurance_premium"]
    assert len(events) >= 1
    assert events[0]["name"] == "Jeevan Anand"


def test_paused_sip_no_events(client):
    _register_login(client, "cal4@e.com")
    ws = _ws(client)
    acc = _account(client, ws)
    folio_id = client.post(f"/api/v1/workspaces/{ws}/mutual-funds",
                           json={"fund_name": "HDFC", "fund_type": "equity"}).json()["id"]
    sip = client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/sips", json={
        "amount": "5000.00", "frequency": "monthly",
        "start_date": "2026-01-01", "sip_date": 1, "account_id": acc,
    }).json()
    client.patch(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/sips/{sip['id']}",
                 json={"status": "paused"})

    r = _events(client, ws)
    events = [e for e in r.json()["events"] if e["event_type"] == "sip_installment"]
    assert len(events) == 0


def test_goal_target_within_horizon(client):
    _register_login(client, "cal5@e.com")
    ws = _ws(client)
    target = (date.today() + relativedelta(months=2)).isoformat()
    client.post(f"/api/v1/workspaces/{ws}/savings-goals", json={
        "goal_name": "Vacation", "target_amount": "50000.00", "target_date": target,
    })

    r = _events(client, ws, months=3)
    events = [e for e in r.json()["events"] if e["event_type"] == "goal_target"]
    assert len(events) == 1
    assert events[0]["name"] == "Vacation"


def test_goal_target_beyond_horizon_excluded(client):
    _register_login(client, "cal6@e.com")
    ws = _ws(client)
    target = (date.today() + relativedelta(months=6)).isoformat()
    client.post(f"/api/v1/workspaces/{ws}/savings-goals", json={
        "goal_name": "Far Goal", "target_amount": "100000.00", "target_date": target,
    })

    r = _events(client, ws, months=3)
    events = [e for e in r.json()["events"] if e["event_type"] == "goal_target"]
    assert len(events) == 0


def test_investment_maturity_within_horizon(client):
    _register_login(client, "cal7@e.com")
    ws = _ws(client)
    maturity = (date.today() + relativedelta(months=1)).isoformat()
    client.post(f"/api/v1/workspaces/{ws}/investments", json={
        "investment_name": "HDFC FD", "investment_type": "fd",
        "invested_amount": "100000.00", "purchase_date": "2026-01-01",
        "maturity_date": maturity,
    })

    r = _events(client, ws, months=3)
    events = [e for e in r.json()["events"] if e["event_type"] == "investment_maturity"]
    assert len(events) == 1
    assert events[0]["name"] == "HDFC FD"


def test_event_type_filter(client):
    _register_login(client, "cal8@e.com")
    ws = _ws(client)
    # Create a loan with emi_due_day
    client.post(f"/api/v1/workspaces/{ws}/loans", json={
        "lender": "HDFC", "loan_name": "Car Loan",
        "loan_type": "car", "original_principal": "500000.00",
        "current_rate": "9.0", "rate_type": "fixed",
        "tenure_months": 60, "start_date": "2026-01-01",
        "emi_due_day": 10,
    })
    # Create an insurance policy
    client.post(f"/api/v1/workspaces/{ws}/insurance", json={
        "provider": "Star Health", "policy_name": "Health Plan",
        "policy_type": "health", "premium_amount": "8000.00",
        "premium_frequency": "yearly", "start_date": "2026-01-01",
        "premium_due_date": 20,
    })

    r = _events(client, ws, event_type="emi_due")
    events = r.json()["events"]
    assert all(e["event_type"] == "emi_due" for e in events)

    r = _events(client, ws, event_type="insurance_premium")
    events = r.json()["events"]
    assert all(e["event_type"] == "insurance_premium" for e in events)


def test_workspace_isolation(client):
    _register_login(client, "calA@e.com")
    wsA = _ws(client)
    client.post(f"/api/v1/workspaces/{wsA}/loans", json={
        "lender": "HDFC", "loan_name": "Loan A",
        "loan_type": "home", "original_principal": "1000000.00",
        "current_rate": "8.5", "rate_type": "floating",
        "tenure_months": 240, "start_date": "2026-01-01",
        "emi_due_day": 5,
    })

    client.post("/api/v1/auth/register",
                json={"email": "calB@e.com", "password": "secret123", "full_name": "CalB"})
    client.post("/api/v1/auth/login", json={"email": "calB@e.com", "password": "secret123"})
    wsB = _ws(client)

    r = _events(client, wsB)
    assert r.status_code == 200
    assert len(r.json()["events"]) == 0
