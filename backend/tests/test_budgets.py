def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _cat(client, ws):
    return client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]


def _account(client, ws):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": "A", "account_type": "savings", "opening_balance": "100000.00"}).json()["id"]


def _pay(client, ws, cat, acc, amount, day="2026-12-10"):
    client.post(f"/api/v1/workspaces/{ws}/expenses",
                json={"category_id": cat, "amount": amount, "expense_date": day,
                      "status": "paid", "account_id": acc})


def test_budget_utilization_statuses(client):
    _register_login(client, "b1@e.com")
    ws = _ws(client)
    cat = _cat(client, ws)
    acc = _account(client, ws)
    bid = client.post(f"/api/v1/workspaces/{ws}/budgets",
                      json={"name": "Dec", "period_type": "month", "period_start": "2026-12-01",
                            "categories": [{"category_id": cat, "limit_amount": "5000.00"}]}).json()["id"]
    _pay(client, ws, cat, acc, "2000.00")
    line = client.get(f"/api/v1/workspaces/{ws}/budgets/{bid}").json()["categories"][0]
    assert line["actual"] == "2000.00"
    assert line["remaining"] == "3000.00"
    assert line["percent_used"] == 40.0
    assert line["status"] == "within"
    _pay(client, ws, cat, acc, "2800.00")  # total 4800 -> 96%
    assert client.get(f"/api/v1/workspaces/{ws}/budgets/{bid}").json()["categories"][0]["status"] == "near"
    _pay(client, ws, cat, acc, "700.00")  # total 5500 -> 110%
    assert client.get(f"/api/v1/workspaces/{ws}/budgets/{bid}").json()["categories"][0]["status"] == "over"


def test_out_of_period_expense_excluded(client):
    _register_login(client, "b2@e.com")
    ws = _ws(client)
    cat = _cat(client, ws)
    acc = _account(client, ws)
    bid = client.post(f"/api/v1/workspaces/{ws}/budgets",
                      json={"name": "Dec", "period_type": "month", "period_start": "2026-12-01",
                            "categories": [{"category_id": cat, "limit_amount": "5000.00"}]}).json()["id"]
    _pay(client, ws, cat, acc, "1000.00", day="2026-11-30")
    assert client.get(f"/api/v1/workspaces/{ws}/budgets/{bid}").json()["categories"][0]["actual"] == "0.00"


def test_duplicate_period_rejected(client):
    _register_login(client, "b3@e.com")
    ws = _ws(client)
    body = {"name": "Dec", "period_type": "month", "period_start": "2026-12-01"}
    assert client.post(f"/api/v1/workspaces/{ws}/budgets", json=body).status_code == 201
    assert client.post(f"/api/v1/workspaces/{ws}/budgets", json=body).status_code == 409


def test_budget_isolation(client):
    _register_login(client, "a@bud.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@bud.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/budgets").status_code == 403
