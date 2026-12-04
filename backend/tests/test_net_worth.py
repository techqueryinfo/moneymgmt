def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _account(client, ws, opening="100000.00"):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": "Bank", "account_type": "savings",
                             "opening_balance": opening}).json()["id"]


def test_net_worth_includes_accounts(client):
    _register_login(client, "nw1@e.com")
    ws = _ws(client)
    _account(client, ws, "50000.00")
    _account(client, ws, "30000.00")

    r = client.get(f"/api/v1/workspaces/{ws}/net-worth")
    assert r.status_code == 200
    data = r.json()
    assert float(data["assets"]["accounts"]) == 80000.00
    assert float(data["net_worth"]) == 80000.00


def test_net_worth_excludes_folio_without_nav(client):
    _register_login(client, "nw2@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "50000.00")

    folio_id = client.post(f"/api/v1/workspaces/{ws}/mutual-funds",
                           json={"fund_name": "HDFC", "fund_type": "equity"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/transactions", json={
        "transaction_date": "2026-01-01",
        "transaction_type": "purchase",
        "units": "100.0",
        "nav": "50.0",
        "amount": "5000.00",
        "account_id": acc,
    })

    r = client.get(f"/api/v1/workspaces/{ws}/net-worth")
    data = r.json()
    # MF excluded since no NAV
    assert float(data["assets"]["mutual_funds"]) == 0.0


def test_net_worth_includes_mf_with_nav(client):
    _register_login(client, "nw3@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "100000.00")

    folio_id = client.post(f"/api/v1/workspaces/{ws}/mutual-funds",
                           json={"fund_name": "HDFC", "fund_type": "equity"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/transactions", json={
        "transaction_date": "2026-01-01",
        "transaction_type": "purchase",
        "units": "100.0",
        "nav": "50.0",
        "amount": "5000.00",
        "account_id": acc,
    })
    client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/nav",
                json={"nav_date": "2026-11-01", "nav": "75.0"})

    r = client.get(f"/api/v1/workspaces/{ws}/net-worth")
    data = r.json()
    assert float(data["assets"]["mutual_funds"]) == 7500.00


def test_net_worth_subtracts_loans(client):
    _register_login(client, "nw4@e.com")
    ws = _ws(client)
    _account(client, ws, "50000.00")

    client.post(f"/api/v1/workspaces/{ws}/loans", json={
        "lender": "HDFC Bank", "loan_name": "Home Loan",
        "loan_type": "home", "original_principal": "1000000.00",
        "current_rate": "8.5", "rate_type": "floating",
        "tenure_months": 240, "start_date": "2026-01-01",
    })

    r = client.get(f"/api/v1/workspaces/{ws}/net-worth")
    data = r.json()
    assert float(data["liabilities"]["loans"]) == 1000000.00
    assert float(data["net_worth"]) == float(data["assets"]["total"]) - 1000000.00
