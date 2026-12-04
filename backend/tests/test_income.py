def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _account(client, ws, opening="0.00"):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": "Salary A/c", "account_type": "salary", "opening_balance": opening}).json()["id"]


def test_expected_income_no_balance_change(client):
    _register_login(client, "inc1@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "100.00")
    client.post(f"/api/v1/workspaces/{ws}/income",
                json={"name": "Salary", "income_type": "salary", "amount": "5000.00"})
    bal = client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()["current_balance"]
    assert bal == "100.00"


def test_receive_income_increases_balance(client):
    _register_login(client, "inc2@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "100.00")
    iid = client.post(f"/api/v1/workspaces/{ws}/income",
                      json={"name": "Salary", "income_type": "salary", "amount": "5000.00"}).json()["id"]
    r = client.post(f"/api/v1/workspaces/{ws}/income/{iid}/receive",
                    json={"account_id": acc, "received_date": "2026-12-02"})
    assert r.status_code == 200
    assert r.json()["status"] == "received"
    bal = client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()["current_balance"]
    assert bal == "5100.00"


def test_create_received_in_one_call(client):
    _register_login(client, "inc3@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "0.00")
    r = client.post(f"/api/v1/workspaces/{ws}/income",
                    json={"name": "Bonus", "income_type": "bonus", "amount": "1000.00",
                          "status": "received", "account_id": acc, "received_date": "2026-12-02"})
    assert r.status_code == 201
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()["current_balance"] == "1000.00"


def test_reverse_income_restores_balance(client):
    _register_login(client, "inc4@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "0.00")
    iid = client.post(f"/api/v1/workspaces/{ws}/income",
                      json={"name": "Salary", "income_type": "salary", "amount": "5000.00",
                            "status": "received", "account_id": acc, "received_date": "2026-12-02"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/income/{iid}/reverse")
    assert client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()["current_balance"] == "0.00"
    assert client.get(f"/api/v1/workspaces/{ws}/income/{iid}").json()["status"] == "reversed"


def test_cannot_edit_received_income(client):
    _register_login(client, "inc5@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "0.00")
    iid = client.post(f"/api/v1/workspaces/{ws}/income",
                      json={"name": "Salary", "income_type": "salary", "amount": "5000.00",
                            "status": "received", "account_id": acc, "received_date": "2026-12-02"}).json()["id"]
    r = client.patch(f"/api/v1/workspaces/{ws}/income/{iid}", json={"amount": "6000.00"})
    assert r.status_code == 409


def test_income_isolation(client):
    _register_login(client, "a@inc.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@inc.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/income").status_code == 403
