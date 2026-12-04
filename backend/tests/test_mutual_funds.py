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


def _folio(client, ws, **kwargs):
    payload = {"fund_name": "HDFC Mid Cap", "fund_type": "equity"}
    payload.update(kwargs)
    return client.post(f"/api/v1/workspaces/{ws}/mutual-funds", json=payload)


def test_create_folio_and_list(client):
    _register_login(client, "mf1@e.com")
    ws = _ws(client)
    r = _folio(client, ws)
    assert r.status_code == 201
    data = r.json()
    assert data["fund_name"] == "HDFC Mid Cap"
    assert data["status"] == "active"
    assert float(data["current_units"]) == 0.0
    assert data["current_value"] is None

    folios = client.get(f"/api/v1/workspaces/{ws}/mutual-funds").json()
    assert len(folios) >= 1


def test_purchase_debits_account(client):
    _register_login(client, "mf2@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "50000.00")
    folio_id = _folio(client, ws).json()["id"]

    r = client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/transactions", json={
        "transaction_date": "2026-01-15",
        "transaction_type": "purchase",
        "units": "100.000",
        "nav": "50.0000",
        "amount": "5000.00",
        "account_id": acc,
    })
    assert r.status_code == 201

    acct = client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()
    assert float(acct["current_balance"]) == 45000.00

    folio = client.get(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}").json()
    assert float(folio["current_units"]) == 100.0


def test_redemption_credits_account(client):
    _register_login(client, "mf3@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "50000.00")
    folio_id = _folio(client, ws).json()["id"]

    client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/transactions", json={
        "transaction_date": "2026-01-15",
        "transaction_type": "purchase",
        "units": "100.000",
        "nav": "50.0000",
        "amount": "5000.00",
        "account_id": acc,
    })

    r = client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/transactions", json={
        "transaction_date": "2026-06-01",
        "transaction_type": "redemption",
        "units": "50.000",
        "nav": "60.0000",
        "amount": "3000.00",
        "account_id": acc,
    })
    assert r.status_code == 201

    acct = client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()
    assert float(acct["current_balance"]) == 48000.00

    folio = client.get(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}").json()
    assert float(folio["current_units"]) == 50.0


def test_cannot_redeem_more_than_held(client):
    _register_login(client, "mf4@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "50000.00")
    folio_id = _folio(client, ws).json()["id"]

    client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/transactions", json={
        "transaction_date": "2026-01-15",
        "transaction_type": "purchase",
        "units": "100.000",
        "nav": "50.0000",
        "amount": "5000.00",
        "account_id": acc,
    })

    r = client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/transactions", json={
        "transaction_date": "2026-06-01",
        "transaction_type": "redemption",
        "units": "200.000",
        "nav": "60.0000",
        "amount": "12000.00",
        "account_id": acc,
    })
    assert r.status_code == 422


def test_reverse_transaction_restores_balance(client):
    _register_login(client, "mf5@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "50000.00")
    folio_id = _folio(client, ws).json()["id"]

    txn = client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/transactions", json={
        "transaction_date": "2026-01-15",
        "transaction_type": "purchase",
        "units": "100.000",
        "nav": "50.0000",
        "amount": "5000.00",
        "account_id": acc,
    }).json()
    tid = txn["id"]

    r = client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/transactions/{tid}/reverse")
    assert r.status_code == 200

    acct = client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()
    assert float(acct["current_balance"]) == 50000.00


def test_nav_drives_current_value(client):
    _register_login(client, "mf6@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "50000.00")
    folio_id = _folio(client, ws).json()["id"]

    client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/transactions", json={
        "transaction_date": "2026-01-15",
        "transaction_type": "purchase",
        "units": "100.000",
        "nav": "50.0000",
        "amount": "5000.00",
        "account_id": acc,
    })

    # No NAV yet
    folio = client.get(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}").json()
    assert folio["current_value"] is None

    client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/nav",
                json={"nav_date": "2026-11-01", "nav": "75.0000"})

    folio = client.get(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}").json()
    assert float(folio["current_value"]) == 7500.00


def test_sip_lifecycle(client):
    _register_login(client, "mf7@e.com")
    ws = _ws(client)
    acc = _account(client, ws)
    folio_id = _folio(client, ws).json()["id"]

    r = client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/sips", json={
        "amount": "5000.00",
        "frequency": "monthly",
        "start_date": "2026-01-01",
        "sip_date": 5,
        "account_id": acc,
    })
    assert r.status_code == 201
    sip_id = r.json()["id"]

    r = client.patch(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/sips/{sip_id}",
                     json={"status": "paused"})
    assert r.status_code == 200
    assert r.json()["status"] == "paused"

    r = client.patch(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/sips/{sip_id}",
                     json={"status": "stopped"})
    assert r.status_code == 200
    assert r.json()["status"] == "stopped"


def test_workspace_isolation(client):
    _register_login(client, "mfA@e.com")
    wsA = _ws(client)
    folio_id = _folio(client, wsA).json()["id"]

    client.post("/api/v1/auth/register",
                json={"email": "mfB@e.com", "password": "secret123", "full_name": "MFB"})
    client.post("/api/v1/auth/login", json={"email": "mfB@e.com", "password": "secret123"})
    wsB = _ws(client)

    r = client.get(f"/api/v1/workspaces/{wsB}/mutual-funds/{folio_id}")
    assert r.status_code == 404
