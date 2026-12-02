def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _account(client, ws, opening="50000.00"):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": "Bank", "account_type": "savings",
                             "opening_balance": opening}).json()["id"]


def _create_policy(client, ws, **kwargs):
    payload = {
        "provider": "LIC",
        "policy_name": "Jeevan Anand",
        "policy_type": "lic",
        "premium_amount": "12000.00",
        "premium_frequency": "yearly",
        "start_date": "2026-01-01",
        "sum_assured": "1000000.00",
    }
    payload.update(kwargs)
    return client.post(f"/api/v1/workspaces/{ws}/insurance", json=payload)


def test_create_policy_and_list(client):
    _register_login(client, "ins1@e.com")
    ws = _ws(client)
    r = _create_policy(client, ws)
    assert r.status_code == 201
    data = r.json()
    assert data["policy_name"] == "Jeevan Anand"
    assert data["status"] == "active"

    policies = client.get(f"/api/v1/workspaces/{ws}/insurance").json()
    assert len(policies) >= 1


def test_record_premium_debits_account(client):
    _register_login(client, "ins2@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "30000.00")
    policy_id = _create_policy(client, ws).json()["id"]

    r = client.post(f"/api/v1/workspaces/{ws}/insurance/{policy_id}/payments", json={
        "payment_date": "2026-02-01",
        "amount": "12000.00",
        "account_id": acc,
        "period_from": "2026-02-01",
        "period_to": "2027-01-31",
    })
    assert r.status_code == 201

    acct = client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()
    assert float(acct["current_balance"]) == 18000.00


def test_reverse_premium_restores_balance(client):
    _register_login(client, "ins3@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "30000.00")
    policy_id = _create_policy(client, ws).json()["id"]

    payment = client.post(f"/api/v1/workspaces/{ws}/insurance/{policy_id}/payments", json={
        "payment_date": "2026-02-01",
        "amount": "12000.00",
        "account_id": acc,
    }).json()
    pid = payment["id"]

    r = client.post(f"/api/v1/workspaces/{ws}/insurance/{policy_id}/payments/{pid}/reverse")
    assert r.status_code == 200

    acct = client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()
    assert float(acct["current_balance"]) == 30000.00


def test_coverage_summary_active_only(client):
    _register_login(client, "ins4@e.com")
    ws = _ws(client)

    # Create two active policies
    _create_policy(client, ws, policy_name="Life", policy_type="life",
                   sum_assured="2000000.00", premium_amount="20000.00", premium_frequency="yearly")
    _create_policy(client, ws, policy_name="Health", policy_type="health",
                   sum_assured="500000.00", premium_amount="8000.00", premium_frequency="yearly")

    # Archive the second one
    policies = client.get(f"/api/v1/workspaces/{ws}/insurance").json()
    health_id = next(p["id"] for p in policies if p["policy_name"] == "Health")
    client.post(f"/api/v1/workspaces/{ws}/insurance/{health_id}/archive")

    summary = client.get(f"/api/v1/workspaces/{ws}/insurance/summary").json()
    # Only active counts
    assert summary["active_count"] == 1
    # Annual premium from active only (20000 yearly)
    assert float(summary["total_annual_premium"]) == 20000.00


def test_double_reverse_rejected(client):
    _register_login(client, "ins5@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "30000.00")
    policy_id = _create_policy(client, ws).json()["id"]

    payment = client.post(f"/api/v1/workspaces/{ws}/insurance/{policy_id}/payments", json={
        "payment_date": "2026-02-01",
        "amount": "12000.00",
        "account_id": acc,
    }).json()
    pid = payment["id"]

    client.post(f"/api/v1/workspaces/{ws}/insurance/{policy_id}/payments/{pid}/reverse")
    r = client.post(f"/api/v1/workspaces/{ws}/insurance/{policy_id}/payments/{pid}/reverse")
    assert r.status_code == 409


def test_workspace_isolation(client):
    _register_login(client, "insA@e.com")
    wsA = _ws(client)
    policy_id = _create_policy(client, wsA).json()["id"]

    client.post("/api/v1/auth/register",
                json={"email": "insB@e.com", "password": "secret123", "full_name": "InsB"})
    client.post("/api/v1/auth/login", json={"email": "insB@e.com", "password": "secret123"})
    wsB = _ws(client)

    r = client.get(f"/api/v1/workspaces/{wsB}/insurance/{policy_id}")
    assert r.status_code == 404
