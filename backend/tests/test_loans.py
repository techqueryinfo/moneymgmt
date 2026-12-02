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


def _create_loan(client, ws):
    return client.post(f"/api/v1/workspaces/{ws}/loans", json={
        "lender": "HDFC",
        "loan_name": "Home Loan",
        "loan_type": "home",
        "original_principal": "1000000.00",
        "current_rate": "8.5",
        "rate_type": "floating",
        "tenure_months": 240,
        "start_date": "2026-01-01",
    })


def test_create_loan_outstanding_equals_principal(client):
    _register_login(client, "loan1@e.com")
    ws = _ws(client)
    r = _create_loan(client, ws)
    assert r.status_code == 201
    data = r.json()
    assert data["outstanding_principal"] == "1000000.00"
    assert data["status"] == "active"


def test_record_payment_decreases_outstanding(client):
    _register_login(client, "loan2@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "50000.00")
    loan_id = _create_loan(client, ws).json()["id"]

    r = client.post(f"/api/v1/workspaces/{ws}/loans/{loan_id}/payments", json={
        "payment_date": "2026-02-01",
        "total_amount": "8718.00",
        "principal_amount": "1635.00",
        "interest_amount": "7083.00",
        "account_id": acc,
    })
    assert r.status_code == 201

    loan = client.get(f"/api/v1/workspaces/{ws}/loans/{loan_id}").json()
    assert float(loan["outstanding_principal"]) < 1000000.00

    # account balance debited
    acct = client.get(f"/api/v1/workspaces/{ws}/accounts/{acc}").json()
    assert float(acct["current_balance"]) < 50000.00


def test_three_payments_outstanding_decreases(client):
    _register_login(client, "loan3@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "100000.00")
    loan_id = _create_loan(client, ws).json()["id"]
    for i in range(1, 4):
        client.post(f"/api/v1/workspaces/{ws}/loans/{loan_id}/payments", json={
            "payment_date": f"2026-0{i+1}-01",
            "total_amount": "8718.00",
            "principal_amount": "1635.00",
            "interest_amount": "7083.00",
            "account_id": acc,
        })
    loan = client.get(f"/api/v1/workspaces/{ws}/loans/{loan_id}").json()
    expected = 1000000.00 - 3 * 1635.00
    assert abs(float(loan["outstanding_principal"]) - expected) < 2.0


def test_prepayment_decreases_outstanding(client):
    _register_login(client, "loan4@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "200000.00")
    loan_id = _create_loan(client, ws).json()["id"]

    r = client.post(f"/api/v1/workspaces/{ws}/loans/{loan_id}/prepayments", json={
        "payment_date": "2026-03-01",
        "amount": "50000.00",
        "account_id": acc,
    })
    assert r.status_code == 201
    loan = client.get(f"/api/v1/workspaces/{ws}/loans/{loan_id}").json()
    assert abs(float(loan["outstanding_principal"]) - 950000.00) < 2.0


def test_balance_override_takes_precedence(client):
    _register_login(client, "loan5@e.com")
    ws = _ws(client)
    loan_id = _create_loan(client, ws).json()["id"]

    r = client.post(f"/api/v1/workspaces/{ws}/loans/{loan_id}/balance-overrides", json={
        "effective_date": "2026-06-01",
        "balance": "950000.00",
        "source": "lender statement",
    })
    assert r.status_code == 201
    # Outstanding should now reflect override
    loan = client.get(f"/api/v1/workspaces/{ws}/loans/{loan_id}").json()
    assert float(loan["outstanding_principal"]) <= 950000.00


def test_rate_change_recorded(client):
    _register_login(client, "loan6@e.com")
    ws = _ws(client)
    loan_id = _create_loan(client, ws).json()["id"]

    r = client.post(f"/api/v1/workspaces/{ws}/loans/{loan_id}/rate-changes", json={
        "old_rate": "8.5",
        "new_rate": "9.0",
        "effective_date": "2026-07-01",
    })
    assert r.status_code == 201
    # Loan current rate updated
    loan = client.get(f"/api/v1/workspaces/{ws}/loans/{loan_id}").json()
    assert loan["current_rate"] == "9.0000"

    # Rate change shows in history
    changes = client.get(f"/api/v1/workspaces/{ws}/loans/{loan_id}/rate-changes").json()
    assert len(changes) == 1
    assert changes[0]["new_rate"] == "9.0000"


def test_reverse_payment_restores_outstanding(client):
    _register_login(client, "loan7@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "50000.00")
    loan_id = _create_loan(client, ws).json()["id"]

    payment = client.post(f"/api/v1/workspaces/{ws}/loans/{loan_id}/payments", json={
        "payment_date": "2026-02-01",
        "total_amount": "8718.00",
        "principal_amount": "1635.00",
        "interest_amount": "7083.00",
        "account_id": acc,
    }).json()
    pid = payment["id"]

    outstanding_after = float(client.get(f"/api/v1/workspaces/{ws}/loans/{loan_id}").json()["outstanding_principal"])

    client.post(f"/api/v1/workspaces/{ws}/loans/{loan_id}/payments/{pid}/reverse")

    outstanding_restored = float(client.get(f"/api/v1/workspaces/{ws}/loans/{loan_id}").json()["outstanding_principal"])
    assert outstanding_restored > outstanding_after


def test_closed_loan_rejects_payment(client):
    _register_login(client, "loan8@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "50000.00")
    loan_id = _create_loan(client, ws).json()["id"]

    client.post(f"/api/v1/workspaces/{ws}/loans/{loan_id}/close")

    r = client.post(f"/api/v1/workspaces/{ws}/loans/{loan_id}/payments", json={
        "payment_date": "2026-02-01",
        "total_amount": "8718.00",
        "principal_amount": "1635.00",
        "interest_amount": "7083.00",
        "account_id": acc,
    })
    assert r.status_code == 409


def test_workspace_isolation(client):
    _register_login(client, "loanA@e.com")
    wsA = _ws(client)
    loan_id = _create_loan(client, wsA).json()["id"]

    # Register second user and try to access first user's loan
    client.post("/api/v1/auth/register",
                json={"email": "loanB@e.com", "password": "secret123", "full_name": "LoanB"})
    client.post("/api/v1/auth/login", json={"email": "loanB@e.com", "password": "secret123"})
    wsB = _ws(client)

    # Try to access loan under wrong workspace
    r = client.get(f"/api/v1/workspaces/{wsB}/loans/{loan_id}")
    assert r.status_code == 404


def test_schedule_returns_estimate(client):
    _register_login(client, "loan9@e.com")
    ws = _ws(client)
    loan_id = _create_loan(client, ws).json()["id"]
    r = client.get(f"/api/v1/workspaces/{ws}/loans/{loan_id}/schedule")
    assert r.status_code == 200
    data = r.json()
    assert data["is_estimate"] is True
    assert len(data["segments"]) >= 1
