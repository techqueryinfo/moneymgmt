def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_cash_flow_net_and_transfer_excluded(client):
    _register_login(client, "cf@e.com")
    ws = _ws(client)
    cat = client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]
    a = client.post(f"/api/v1/workspaces/{ws}/accounts",
                    json={"name": "A", "account_type": "savings", "opening_balance": "0.00"}).json()["id"]
    b = client.post(f"/api/v1/workspaces/{ws}/accounts",
                    json={"name": "B", "account_type": "savings", "opening_balance": "0.00"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/income",
                json={"name": "Salary", "income_type": "salary", "amount": "5000.00",
                      "status": "received", "account_id": a, "received_date": "2026-12-05"})
    client.post(f"/api/v1/workspaces/{ws}/expenses",
                json={"category_id": cat, "amount": "1200.00", "expense_date": "2026-12-06",
                      "status": "paid", "account_id": a})
    client.post(f"/api/v1/workspaces/{ws}/transfers",
                json={"from_account_id": a, "to_account_id": b, "amount": "1000.00",
                      "transfer_date": "2026-12-07"})
    r = client.get(f"/api/v1/workspaces/{ws}/reports/cash-flow?period_type=month&anchor=2026-12-15").json()
    assert r["income_received"] == "5000.00"
    assert r["expenses_paid"] == "1200.00"
    assert r["net"] == "3800.00"  # transfer not counted


def test_reports_isolation(client):
    _register_login(client, "a@cf.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@cf.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/reports/cash-flow").status_code == 403
