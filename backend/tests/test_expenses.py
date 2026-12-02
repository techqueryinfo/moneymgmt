def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _cat(client, ws):
    return client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]


def _member(client, ws):
    return client.get(f"/api/v1/workspaces/{ws}/family-members").json()[0]["id"]


def _account(client, ws, opening="1000.00"):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": "A", "account_type": "savings", "opening_balance": opening}).json()["id"]


def test_pay_expense_decreases_balance(client):
    _register_login(client, "ex1@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "1000.00")
    eid = client.post(f"/api/v1/workspaces/{ws}/expenses",
                      json={"category_id": _cat(client, ws), "amount": "300.00",
                            "expense_date": "2026-12-02", "status": "paid", "account_id": acc}).json()["id"]
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()["current_balance"] == "700.00"
    assert client.get(f"/api/v1/workspaces/{ws}/expenses/{eid}").json()["status"] == "paid"


def test_split_allocation_sum_enforced(client):
    _register_login(client, "ex2@e.com")
    ws = _ws(client)
    m = _member(client, ws)
    bad = client.post(f"/api/v1/workspaces/{ws}/expenses",
                      json={"category_id": _cat(client, ws), "amount": "300.00", "expense_date": "2026-12-02",
                            "allocations": [{"member_id": m, "amount": "100.00"}]})
    assert bad.status_code == 400
    good = client.post(f"/api/v1/workspaces/{ws}/expenses",
                       json={"category_id": _cat(client, ws), "amount": "300.00", "expense_date": "2026-12-02",
                             "allocations": [{"member_id": m, "amount": "300.00"}]})
    assert good.status_code == 201
    assert len(good.json()["allocations"]) == 1


def test_split_not_double_counted_in_totals(client):
    _register_login(client, "ex3@e.com")
    ws = _ws(client)
    m = _member(client, ws)
    acc = _account(client, ws, "1000.00")
    cat = _cat(client, ws)
    client.post(f"/api/v1/workspaces/{ws}/expenses",
                json={"category_id": cat, "amount": "300.00", "expense_date": "2026-12-05",
                      "status": "paid", "account_id": acc,
                      "allocations": [{"member_id": m, "amount": "300.00"}]})
    totals = client.get(f"/api/v1/workspaces/{ws}/expenses/category-totals?month=2026-12").json()
    row = next(t for t in totals if t["category_id"] == cat)
    assert row["total"] == "300.00"  # counted once, not the allocation on top


def test_cancel_only_from_planned(client):
    _register_login(client, "ex4@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "1000.00")
    eid = client.post(f"/api/v1/workspaces/{ws}/expenses",
                      json={"category_id": _cat(client, ws), "amount": "50.00", "expense_date": "2026-12-02",
                            "status": "paid", "account_id": acc}).json()["id"]
    assert client.post(f"/api/v1/workspaces/{ws}/expenses/{eid}/cancel").status_code == 409


def test_reverse_paid_expense_restores_balance(client):
    _register_login(client, "ex5@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "1000.00")
    eid = client.post(f"/api/v1/workspaces/{ws}/expenses",
                      json={"category_id": _cat(client, ws), "amount": "300.00", "expense_date": "2026-12-02",
                            "status": "paid", "account_id": acc}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/expenses/{eid}/reverse")
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()["current_balance"] == "1000.00"


def test_expense_isolation(client):
    _register_login(client, "a@ex.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@ex.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/expenses").status_code == 403
