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


def _goal(client, ws, **kwargs):
    payload = {"goal_name": "Europe Trip", "target_amount": "200000.00", "target_date": "2027-12-01"}
    payload.update(kwargs)
    return client.post(f"/api/v1/workspaces/{ws}/savings-goals", json=payload)


def test_create_goal(client):
    _register_login(client, "sg1@e.com")
    ws = _ws(client)
    r = _goal(client, ws)
    assert r.status_code == 201
    data = r.json()
    assert data["goal_name"] == "Europe Trip"
    assert data["status"] == "active"
    assert float(data["contributed"]) == 0
    assert float(data["progress_pct"]) == 0


def test_contribution_debits_account(client):
    _register_login(client, "sg2@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "50000.00")
    goal_id = _goal(client, ws).json()["id"]

    r = client.post(f"/api/v1/workspaces/{ws}/savings-goals/{goal_id}/contributions", json={
        "contribution_date": "2026-01-15",
        "amount": "10000.00",
        "account_id": acc,
    })
    assert r.status_code == 201

    acct = client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()
    assert float(acct["current_balance"]) == 40000.00

    goal = client.get(f"/api/v1/workspaces/{ws}/savings-goals/{goal_id}").json()
    assert float(goal["contributed"]) == 10000.00
    assert float(goal["progress_pct"]) == 5.00


def test_reverse_contribution_restores_balance(client):
    _register_login(client, "sg3@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "50000.00")
    goal_id = _goal(client, ws).json()["id"]

    contrib = client.post(f"/api/v1/workspaces/{ws}/savings-goals/{goal_id}/contributions", json={
        "contribution_date": "2026-01-15",
        "amount": "10000.00",
        "account_id": acc,
    }).json()
    cid = contrib["id"]

    r = client.post(f"/api/v1/workspaces/{ws}/savings-goals/{goal_id}/contributions/{cid}/reverse")
    assert r.status_code == 200

    acct = client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()
    assert float(acct["current_balance"]) == 50000.00

    goal = client.get(f"/api/v1/workspaces/{ws}/savings-goals/{goal_id}").json()
    assert float(goal["contributed"]) == 0


def test_completed_goal_rejects_contributions(client):
    _register_login(client, "sg4@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "50000.00")
    goal_id = _goal(client, ws).json()["id"]

    client.post(f"/api/v1/workspaces/{ws}/savings-goals/{goal_id}/complete")

    r = client.post(f"/api/v1/workspaces/{ws}/savings-goals/{goal_id}/contributions", json={
        "contribution_date": "2026-01-15",
        "amount": "5000.00",
        "account_id": acc,
    })
    assert r.status_code == 409


def test_workspace_isolation(client):
    _register_login(client, "sgA@e.com")
    wsA = _ws(client)
    goal_id = _goal(client, wsA).json()["id"]

    client.post("/api/v1/auth/register",
                json={"email": "sgB@e.com", "password": "secret123", "full_name": "SGB"})
    client.post("/api/v1/auth/login", json={"email": "sgB@e.com", "password": "secret123"})
    wsB = _ws(client)

    r = client.get(f"/api/v1/workspaces/{wsB}/savings-goals/{goal_id}")
    assert r.status_code == 404
