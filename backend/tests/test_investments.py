def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _create_inv(client, ws, **kwargs):
    payload = {
        "investment_name": "HDFC FD",
        "investment_type": "fd",
        "invested_amount": "100000.00",
        "purchase_date": "2026-01-01",
    }
    payload.update(kwargs)
    return client.post(f"/api/v1/workspaces/{ws}/investments", json=payload)


def test_create_investment(client):
    _register_login(client, "inv1@e.com")
    ws = _ws(client)
    r = _create_inv(client, ws)
    assert r.status_code == 201
    data = r.json()
    assert data["investment_name"] == "HDFC FD"
    assert data["status"] == "active"
    assert float(data["current_value"]) == 100000.00


def test_update_current_value(client):
    _register_login(client, "inv2@e.com")
    ws = _ws(client)
    inv_id = _create_inv(client, ws).json()["id"]

    r = client.patch(f"/api/v1/workspaces/{ws}/investments/{inv_id}",
                     json={"current_value": "105000.00"})
    assert r.status_code == 200
    assert float(r.json()["current_value"]) == 105000.00


def test_summary_by_type(client):
    _register_login(client, "inv3@e.com")
    ws = _ws(client)
    _create_inv(client, ws, investment_name="FD1", investment_type="fd", invested_amount="50000.00")
    _create_inv(client, ws, investment_name="PPF", investment_type="ppf", invested_amount="30000.00")
    _create_inv(client, ws, investment_name="FD2", investment_type="fd", invested_amount="20000.00")

    r = client.get(f"/api/v1/workspaces/{ws}/investments/summary")
    assert r.status_code == 200
    data = r.json()
    assert float(data["total_invested"]) == 100000.00
    fd = next(t for t in data["by_type"] if t["investment_type"] == "fd")
    assert fd["count"] == 2
    assert float(fd["total_invested"]) == 70000.00


def test_close_rejects_further_edit(client):
    _register_login(client, "inv4@e.com")
    ws = _ws(client)
    inv_id = _create_inv(client, ws).json()["id"]

    r = client.post(f"/api/v1/workspaces/{ws}/investments/{inv_id}/close")
    assert r.status_code == 200
    assert r.json()["status"] == "closed"

    r = client.patch(f"/api/v1/workspaces/{ws}/investments/{inv_id}",
                     json={"current_value": "110000.00"})
    assert r.status_code == 409


def test_workspace_isolation(client):
    _register_login(client, "invA@e.com")
    wsA = _ws(client)
    inv_id = _create_inv(client, wsA).json()["id"]

    client.post("/api/v1/auth/register",
                json={"email": "invB@e.com", "password": "secret123", "full_name": "InvB"})
    client.post("/api/v1/auth/login", json={"email": "invB@e.com", "password": "secret123"})
    wsB = _ws(client)

    r = client.get(f"/api/v1/workspaces/{wsB}/investments/{inv_id}")
    assert r.status_code == 404
