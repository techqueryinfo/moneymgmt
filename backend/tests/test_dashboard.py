from datetime import date


def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_safe_to_spend_components(client):
    _register_login(client, "d1@e.com")
    ws = _ws(client)
    cat = client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]
    client.post(f"/api/v1/workspaces/{ws}/accounts",
                json={"name": "A", "account_type": "savings", "opening_balance": "10000.00"})
    today = date.today().isoformat()
    client.post(f"/api/v1/workspaces/{ws}/expenses",
                json={"category_id": cat, "amount": "2000.00", "expense_date": today, "status": "planned"})
    s = client.get(f"/api/v1/workspaces/{ws}/dashboard/summary?reserve=500").json()["safe_to_spend"]
    assert s["available_cash"] == "10000.00"
    assert s["committed_out"] == "2000.00"
    assert s["reserve"] == "500.00"
    assert s["safe_to_spend"] == "7500.00"  # 10000 + 0 - 2000 - 500
    assert s["excludes_planned_savings"] is True
    assert s["insufficient_data"] is False


def test_insufficient_data_without_accounts(client):
    _register_login(client, "d2@e.com")
    ws = _ws(client)
    s = client.get(f"/api/v1/workspaces/{ws}/dashboard/summary").json()["safe_to_spend"]
    assert s["insufficient_data"] is True


def test_summary_month_scoped_and_recent(client):
    _register_login(client, "d3@e.com")
    ws = _ws(client)
    acc = client.post(f"/api/v1/workspaces/{ws}/accounts",
                      json={"name": "A", "account_type": "savings", "opening_balance": "0.00"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/income",
                json={"name": "Salary", "income_type": "salary", "amount": "5000.00",
                      "status": "received", "account_id": acc, "received_date": "2026-12-05"})
    body = client.get(f"/api/v1/workspaces/{ws}/dashboard/summary?month=2026-12").json()
    assert body["income_received"] == "5000.00"
    assert any(r["kind"] == "income" for r in body["recent"])


def test_dashboard_isolation(client):
    _register_login(client, "a@dash.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@dash.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/dashboard/summary").status_code == 403
