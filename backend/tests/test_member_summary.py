def _register_login(client, email):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "secret123", "full_name": email.split("@")[0]},
    )
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws_id(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _self_member_id(client, ws):
    members = client.get(f"/api/v1/workspaces/{ws}/family-members").json()
    return next(m["id"] for m in members if m["relation"] == "self")


def _make_account(client, ws, name="Checking"):
    return client.post(
        f"/api/v1/workspaces/{ws}/accounts",
        json={"name": name, "account_type": "savings", "opening_balance": "0.00"},
    ).json()["id"]


def _first_category(client, ws):
    return client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]


def test_member_summary_empty(client):
    _register_login(client, "msumm1@example.com")
    ws = _ws_id(client)
    mid = _self_member_id(client, ws)
    r = client.get(f"/api/v1/workspaces/{ws}/family-members/{mid}/summary")
    assert r.status_code == 200
    data = r.json()
    assert float(data["income_received"]) == 0.0
    assert float(data["expenses_paid"]) == 0.0
    assert float(data["net"]) == 0.0
    assert float(data["loans"]["total_outstanding"]) == 0.0
    assert data["loans"]["items"] == []
    assert float(data["investments"]["total_invested"]) == 0.0
    assert data["investments"]["items"] == []
    assert float(data["mutual_funds"]["total_current_value"]) == 0.0
    assert data["savings_goals"] == []


def test_member_summary_with_income(client):
    _register_login(client, "msumm2@example.com")
    ws = _ws_id(client)
    mid = _self_member_id(client, ws)
    acc = _make_account(client, ws)
    r = client.post(
        f"/api/v1/workspaces/{ws}/income",
        json={
            "name": "November Salary",
            "income_type": "salary",
            "amount": "50000",
            "status": "received",
            "account_id": acc,
            "received_date": "2026-11-01",
            "received_by_member_id": mid,
        },
    )
    assert r.status_code == 201
    r = client.get(f"/api/v1/workspaces/{ws}/family-members/{mid}/summary")
    assert r.status_code == 200
    assert float(r.json()["income_received"]) == 50000.0


def test_member_summary_with_expenses(client):
    _register_login(client, "msumm3@example.com")
    ws = _ws_id(client)
    mid = _self_member_id(client, ws)
    acc = _make_account(client, ws)
    cat = _first_category(client, ws)
    r = client.post(
        f"/api/v1/workspaces/{ws}/expenses",
        json={
            "amount": "1200",
            "expense_date": "2026-11-05",
            "description": "Weekly groceries",
            "status": "paid",
            "account_id": acc,
            "category_id": cat,
            "paid_by_member_id": mid,
        },
    )
    assert r.status_code == 201, r.text
    r = client.get(f"/api/v1/workspaces/{ws}/family-members/{mid}/summary")
    assert r.status_code == 200
    assert float(r.json()["expenses_paid"]) == 1200.0


def test_member_summary_net_calculation(client):
    _register_login(client, "msumm4@example.com")
    ws = _ws_id(client)
    mid = _self_member_id(client, ws)
    acc = _make_account(client, ws)
    cat = _first_category(client, ws)
    client.post(
        f"/api/v1/workspaces/{ws}/income",
        json={
            "name": "Freelance project",
            "income_type": "freelance",
            "amount": "30000",
            "status": "received",
            "account_id": acc,
            "received_date": "2026-11-01",
            "received_by_member_id": mid,
        },
    )
    client.post(
        f"/api/v1/workspaces/{ws}/expenses",
        json={
            "amount": "10000",
            "expense_date": "2026-11-01",
            "description": "Monthly rent",
            "status": "paid",
            "account_id": acc,
            "category_id": cat,
            "paid_by_member_id": mid,
        },
    )
    r = client.get(f"/api/v1/workspaces/{ws}/family-members/{mid}/summary")
    data = r.json()
    assert float(data["income_received"]) == 30000.0
    assert float(data["expenses_paid"]) == 10000.0
    assert float(data["net"]) == 20000.0


def test_member_summary_with_loan(client):
    _register_login(client, "msumm5@example.com")
    ws = _ws_id(client)
    mid = _self_member_id(client, ws)
    r = client.post(
        f"/api/v1/workspaces/{ws}/loans",
        json={
            "loan_name": "Home Loan",
            "lender": "HDFC",
            "loan_type": "home",
            "original_principal": "5000000",
            "current_rate": "8.5",
            "rate_type": "fixed",
            "tenure_months": 240,
            "start_date": "2024-01-01",
            "member_id": mid,
        },
    )
    assert r.status_code == 201, r.text
    summary = client.get(f"/api/v1/workspaces/{ws}/family-members/{mid}/summary").json()
    assert float(summary["loans"]["total_outstanding"]) == 5000000.0
    assert len(summary["loans"]["items"]) == 1
    assert summary["loans"]["items"][0]["loan_name"] == "Home Loan"


def test_member_summary_404_for_unknown_member(client):
    _register_login(client, "msumm6@example.com")
    ws = _ws_id(client)
    fake_id = "00000000-0000-0000-0000-000000000099"
    r = client.get(f"/api/v1/workspaces/{ws}/family-members/{fake_id}/summary")
    assert r.status_code == 404


def test_member_summary_with_investment(client):
    _register_login(client, "msumm7@example.com")
    ws = _ws_id(client)
    mid = _self_member_id(client, ws)
    r = client.post(
        f"/api/v1/workspaces/{ws}/investments",
        json={
            "investment_name": "FD with HDFC",
            "investment_type": "fd",
            "invested_amount": "100000",
            "purchase_date": "2024-06-01",
            "member_id": mid,
        },
    )
    assert r.status_code == 201, r.text
    summary = client.get(f"/api/v1/workspaces/{ws}/family-members/{mid}/summary").json()
    # current_value defaults to invested_amount on creation
    assert float(summary["investments"]["total_invested"]) == 100000.0
    assert float(summary["investments"]["total_current_value"]) == 100000.0
    assert len(summary["investments"]["items"]) == 1
    assert summary["investments"]["items"][0]["investment_name"] == "FD with HDFC"
