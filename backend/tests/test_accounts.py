def _register_login(client, email):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "secret123", "full_name": email.split("@")[0]},
    )
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws_id(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_create_account_sets_current_balance_and_snapshot(client):
    _register_login(client, "acc@example.com")
    ws = _ws_id(client)
    r = client.post(
        f"/api/v1/workspaces/{ws}/accounts",
        json={"name": "Savings", "account_type": "savings", "opening_balance": "1000.00"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["current_balance"] == "1000.00"
    aid = body["id"]
    hist = client.get(f"/api/v1/workspaces/{ws}/accounts/{aid}/balance-history").json()
    assert len(hist) == 1
    assert hist[0]["balance"] == "1000.00"


def test_balance_update_adds_snapshot_and_updates_current(client):
    _register_login(client, "acc2@example.com")
    ws = _ws_id(client)
    aid = client.post(
        f"/api/v1/workspaces/{ws}/accounts",
        json={"name": "Wallet", "account_type": "cash_wallet", "opening_balance": "500.00"},
    ).json()["id"]
    r = client.post(
        f"/api/v1/workspaces/{ws}/accounts/{aid}/balance",
        json={"balance": "750.50", "effective_date": "2026-12-01", "note": "top-up"},
    )
    assert r.status_code == 201
    acc = client.get(f"/api/v1/workspaces/{ws}/accounts/{aid}").json()
    assert acc["current_balance"] == "750.50"
    hist = client.get(f"/api/v1/workspaces/{ws}/accounts/{aid}/balance-history").json()
    assert len(hist) == 2
    assert hist[0]["balance"] == "750.50"  # most recent first


def test_close_account_filter(client):
    _register_login(client, "acc3@example.com")
    ws = _ws_id(client)
    aid = client.post(
        f"/api/v1/workspaces/{ws}/accounts",
        json={"name": "Old", "account_type": "other"},
    ).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/accounts/{aid}/close")
    active = client.get(f"/api/v1/workspaces/{ws}/accounts?status=active").json()
    assert all(a["id"] != aid for a in active)


def test_account_isolation(client):
    _register_login(client, "a@acc.com")
    a_ws = _ws_id(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@acc.com")
    r = client.get(f"/api/v1/workspaces/{a_ws}/accounts")
    assert r.status_code == 403


def test_viewer_cannot_create_account(client, db_session):
    # Owner A creates a workspace; add B as a viewer directly, then B tries to write.
    import uuid as _uuid

    from app.modules.users.models import User
    from app.modules.workspaces.models import WorkspaceMember

    _register_login(client, "ownerx@acc.com")
    a_ws = _ws_id(client)
    client.post("/api/v1/auth/logout")

    _register_login(client, "viewerx@acc.com")
    viewer = db_session.query(User).filter_by(email="viewerx@acc.com").one()
    db_session.add(
        WorkspaceMember(
            workspace_id=_uuid.UUID(a_ws), user_id=viewer.id, role="viewer", member_relation="other"
        )
    )
    db_session.commit()

    r = client.post(
        f"/api/v1/workspaces/{a_ws}/accounts",
        json={"name": "X", "account_type": "savings"},
    )
    assert r.status_code == 403
