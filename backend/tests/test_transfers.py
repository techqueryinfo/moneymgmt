def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _account(client, ws, name, opening):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": name, "account_type": "savings", "opening_balance": opening}).json()["id"]


def test_transfer_moves_balance_both_sides(client):
    _register_login(client, "tr1@e.com")
    ws = _ws(client)
    a = _account(client, ws, "A", "1000.00")
    b = _account(client, ws, "B", "0.00")
    r = client.post(f"/api/v1/workspaces/{ws}/transfers",
                    json={"from_account_id": a, "to_account_id": b, "amount": "400.00",
                          "transfer_date": "2026-12-02"})
    assert r.status_code == 201
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{a}").json()["current_balance"] == "600.00"
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{b}").json()["current_balance"] == "400.00"


def test_transfer_same_account_rejected(client):
    _register_login(client, "tr2@e.com")
    ws = _ws(client)
    a = _account(client, ws, "A", "1000.00")
    r = client.post(f"/api/v1/workspaces/{ws}/transfers",
                    json={"from_account_id": a, "to_account_id": a, "amount": "100.00",
                          "transfer_date": "2026-12-02"})
    assert r.status_code == 400


def test_transfer_not_in_expense_or_income_totals(client):
    _register_login(client, "tr3@e.com")
    ws = _ws(client)
    a = _account(client, ws, "A", "1000.00")
    b = _account(client, ws, "B", "0.00")
    client.post(f"/api/v1/workspaces/{ws}/transfers",
                json={"from_account_id": a, "to_account_id": b, "amount": "400.00",
                      "transfer_date": "2026-12-02"})
    # No expenses and no income were created by the transfer
    assert client.get(f"/api/v1/workspaces/{ws}/expenses").json() == []
    assert client.get(f"/api/v1/workspaces/{ws}/income").json() == []


def test_reverse_transfer_restores_both(client):
    _register_login(client, "tr4@e.com")
    ws = _ws(client)
    a = _account(client, ws, "A", "1000.00")
    b = _account(client, ws, "B", "0.00")
    tid = client.post(f"/api/v1/workspaces/{ws}/transfers",
                      json={"from_account_id": a, "to_account_id": b, "amount": "400.00",
                            "transfer_date": "2026-12-02"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/transfers/{tid}/reverse")
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{a}").json()["current_balance"] == "1000.00"
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{b}").json()["current_balance"] == "0.00"


def test_transfer_isolation(client):
    _register_login(client, "a@tr.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@tr.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/transfers").status_code == 403
