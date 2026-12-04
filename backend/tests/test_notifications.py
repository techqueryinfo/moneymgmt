import datetime


def _register_login(client, email):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "secret123", "full_name": email.split("@")[0]},
    )
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws_id(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _first_category(client, ws):
    return client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]


def _make_account(client, ws):
    return client.post(
        f"/api/v1/workspaces/{ws}/accounts",
        json={"name": "Main", "account_type": "savings", "opening_balance": "0.00"},
    ).json()["id"]


def test_notifications_empty_workspace(client):
    _register_login(client, "notif1@example.com")
    ws = _ws_id(client)
    r = client.get(f"/api/v1/workspaces/{ws}/notifications")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_budget_over_alert(client):
    _register_login(client, "notif2@example.com")
    ws = _ws_id(client)
    acc = _make_account(client, ws)
    cat = _first_category(client, ws)

    # Create a budget for current month with small limit
    today = datetime.date.today()
    period_start = today.replace(day=1).isoformat()
    budget_id = client.post(
        f"/api/v1/workspaces/{ws}/budgets",
        json={
            "name": "Monthly",
            "period_type": "month",
            "period_start": period_start,
            "overall_limit": "100.00",
            "categories": [{"category_id": cat, "limit_amount": "50.00"}],
        },
    ).json()["id"]

    # Spend over the limit
    client.post(
        f"/api/v1/workspaces/{ws}/expenses",
        json={
            "category_id": cat,
            "amount": "200.00",
            "expense_date": today.isoformat(),
            "status": "paid",
            "account_id": acc,
        },
    )

    r = client.get(f"/api/v1/workspaces/{ws}/notifications")
    assert r.status_code == 200
    alerts = r.json()
    types = [a["alert_type"] for a in alerts]
    assert "budget_over" in types
    budget_alert = next(a for a in alerts if a["alert_type"] == "budget_over")
    assert budget_alert["severity"] == "critical"
    assert budget_id in budget_alert["alert_key"]


def test_dismiss_alert(client):
    _register_login(client, "notif3@example.com")
    ws = _ws_id(client)
    acc = _make_account(client, ws)
    cat = _first_category(client, ws)

    today = datetime.date.today()
    period_start = today.replace(day=1).isoformat()
    client.post(
        f"/api/v1/workspaces/{ws}/budgets",
        json={
            "name": "Monthly",
            "period_type": "month",
            "period_start": period_start,
            "overall_limit": "10.00",
            "categories": [],
        },
    )
    client.post(
        f"/api/v1/workspaces/{ws}/expenses",
        json={
            "category_id": cat,
            "amount": "50.00",
            "expense_date": today.isoformat(),
            "status": "paid",
            "account_id": acc,
        },
    )

    # Get alerts - there should be a budget_over
    alerts = client.get(f"/api/v1/workspaces/{ws}/notifications").json()
    budget_alert = next((a for a in alerts if a["alert_type"] == "budget_over"), None)
    assert budget_alert is not None

    # Dismiss it
    r = client.post(
        f"/api/v1/workspaces/{ws}/notifications/dismiss",
        json={"alert_key": budget_alert["alert_key"]},
    )
    assert r.status_code == 204

    # Should no longer appear
    alerts_after = client.get(f"/api/v1/workspaces/{ws}/notifications").json()
    types_after = [a["alert_type"] for a in alerts_after]
    assert "budget_over" not in types_after


def test_emi_due_alert(client):
    _register_login(client, "notif4@example.com")
    ws = _ws_id(client)

    today = datetime.date.today()
    # Create a loan with EMI due today (day of month = today's day)
    r = client.post(
        f"/api/v1/workspaces/{ws}/loans",
        json={
            "loan_name": "Car Loan",
            "lender": "ICICI",
            "loan_type": "vehicle",
            "original_principal": "500000",
            "current_rate": "9.5",
            "rate_type": "fixed",
            "tenure_months": 60,
            "start_date": "2024-01-01",
            "emi_due_day": today.day,
            "emi_amount": "10000",
        },
    )
    assert r.status_code == 201, r.text

    alerts = client.get(f"/api/v1/workspaces/{ws}/notifications").json()
    types = [a["alert_type"] for a in alerts]
    assert "emi_due" in types


def test_savings_goal_milestone_alert(client):
    _register_login(client, "notif5@example.com")
    ws = _ws_id(client)
    acc = _make_account(client, ws)

    # Create a savings goal
    goal_id = client.post(
        f"/api/v1/workspaces/{ws}/savings-goals",
        json={
            "goal_name": "Emergency Fund",
            "target_amount": "100000",
            "target_date": "2027-12-31",
        },
    ).json()["id"]

    # Contribute 60% of target
    client.post(
        f"/api/v1/workspaces/{ws}/savings-goals/{goal_id}/contributions",
        json={"amount": "60000", "contribution_date": "2026-11-01", "account_id": acc},
    )

    alerts = client.get(f"/api/v1/workspaces/{ws}/notifications").json()
    goal_alerts = [a for a in alerts if a["alert_type"] == "goal_milestone"]
    assert any(a["meta"]["goal_id"] == goal_id for a in goal_alerts)


def test_notifications_isolation(client):
    _register_login(client, "notifA@example.com")
    ws_a = _ws_id(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "notifB@example.com")
    r = client.get(f"/api/v1/workspaces/{ws_a}/notifications")
    assert r.status_code == 403
