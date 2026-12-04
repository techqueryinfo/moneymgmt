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


def _csv_rows(text):
    lines = [l for l in text.strip().split("\n") if l]
    header = lines[0].split(",")
    return [dict(zip(header, l.split(","))) for l in lines[1:]]


def test_export_income_csv(client):
    _register_login(client, "exp1@e.com")
    ws = _ws(client)
    acc = _account(client, ws)
    client.post(f"/api/v1/workspaces/{ws}/income", json={
        "name": "Salary", "income_type": "salary", "amount": "50000.00",
        "status": "received", "account_id": acc, "received_date": "2026-12-01",
    })
    r = client.get(f"/api/v1/workspaces/{ws}/export/income")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    assert 'filename="income.csv"' in r.headers["content-disposition"]
    rows = _csv_rows(r.text)
    assert len(rows) == 1
    assert rows[0]["name"] == "Salary"
    assert rows[0]["amount"] == "50000.00"


def test_export_income_date_filter(client):
    _register_login(client, "exp2@e.com")
    ws = _ws(client)
    acc = _account(client, ws)
    client.post(f"/api/v1/workspaces/{ws}/income", json={
        "name": "Jan", "income_type": "salary", "amount": "5000.00",
        "status": "received", "account_id": acc, "received_date": "2026-01-15",
    })
    client.post(f"/api/v1/workspaces/{ws}/income", json={
        "name": "Dec", "income_type": "salary", "amount": "6000.00",
        "status": "received", "account_id": acc, "received_date": "2026-12-15",
    })
    r = client.get(f"/api/v1/workspaces/{ws}/export/income?start_date=2026-12-01&end_date=2026-12-31")
    rows = _csv_rows(r.text)
    assert len(rows) == 1
    assert rows[0]["name"] == "Dec"


def test_export_expenses_csv(client):
    _register_login(client, "exp3@e.com")
    ws = _ws(client)
    acc = _account(client, ws)
    cat = client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]
    client.post(f"/api/v1/workspaces/{ws}/expenses", json={
        "category_id": cat, "amount": "1500.00", "expense_date": "2026-12-01",
        "status": "paid", "account_id": acc, "merchant": "Grocery",
    })
    r = client.get(f"/api/v1/workspaces/{ws}/export/expenses")
    assert r.status_code == 200
    rows = _csv_rows(r.text)
    assert len(rows) == 1
    assert rows[0]["merchant"] == "Grocery"
    assert rows[0]["amount"] == "1500.00"


def test_export_loan_payments_csv(client):
    _register_login(client, "exp4@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "500000.00")
    loan_id = client.post(f"/api/v1/workspaces/{ws}/loans", json={
        "lender": "HDFC", "loan_name": "Car", "loan_type": "car",
        "original_principal": "300000.00", "current_rate": "9.0",
        "rate_type": "fixed", "tenure_months": 48, "start_date": "2026-01-01",
    }).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/loans/{loan_id}/payments", json={
        "account_id": acc, "payment_date": "2026-02-01",
        "total_amount": "7000.00", "principal_amount": "5000.00", "interest_amount": "2000.00",
    })
    r = client.get(f"/api/v1/workspaces/{ws}/export/loan-payments")
    assert r.status_code == 200
    rows = _csv_rows(r.text)
    assert len(rows) == 1
    assert rows[0]["loan_name"] == "Car"
    assert rows[0]["total_amount"] == "7000.00"


def test_export_insurance_csv(client):
    _register_login(client, "exp5@e.com")
    ws = _ws(client)
    client.post(f"/api/v1/workspaces/{ws}/insurance", json={
        "policy_name": "LIC Term", "insurer": "LIC", "policy_type": "term",
        "provider": "LIC of India", "premium_frequency": "annual",
        "start_date": "2026-01-01", "premium_amount": "12000.00",
        "coverage_amount": "5000000.00",
    })
    r = client.get(f"/api/v1/workspaces/{ws}/export/insurance")
    assert r.status_code == 200
    rows = _csv_rows(r.text)
    assert len(rows) == 1
    assert rows[0]["policy_name"] == "LIC Term"


def test_export_investments_csv(client):
    _register_login(client, "exp6@e.com")
    ws = _ws(client)
    client.post(f"/api/v1/workspaces/{ws}/investments", json={
        "investment_name": "HDFC FD", "investment_type": "fd",
        "invested_amount": "100000.00", "purchase_date": "2026-01-01",
    })
    r = client.get(f"/api/v1/workspaces/{ws}/export/investments")
    assert r.status_code == 200
    rows = _csv_rows(r.text)
    assert len(rows) == 1
    assert rows[0]["investment_name"] == "HDFC FD"


def test_export_mf_transactions_csv(client):
    _register_login(client, "exp7@e.com")
    ws = _ws(client)
    acc = _account(client, ws)
    folio_id = client.post(f"/api/v1/workspaces/{ws}/mutual-funds",
                           json={"fund_name": "Axis Bluechip", "fund_type": "equity"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/transactions", json={
        "transaction_date": "2026-01-01", "transaction_type": "purchase",
        "units": "100.0", "nav": "50.0", "amount": "5000.00", "account_id": acc,
    })
    r = client.get(f"/api/v1/workspaces/{ws}/export/mf-transactions")
    assert r.status_code == 200
    rows = _csv_rows(r.text)
    assert len(rows) == 1
    assert rows[0]["fund_name"] == "Axis Bluechip"
    assert rows[0]["transaction_type"] == "purchase"


def test_export_income_trend_csv(client):
    _register_login(client, "exp8@e.com")
    ws = _ws(client)
    r = client.get(f"/api/v1/workspaces/{ws}/export/income-trend?months=3")
    assert r.status_code == 200
    rows = _csv_rows(r.text)
    assert len(rows) == 3
    assert "month" in rows[0]
    assert "income" in rows[0]
    assert "expenses" in rows[0]
    assert "net" in rows[0]


def test_export_investment_portfolio_csv(client):
    _register_login(client, "exp9@e.com")
    ws = _ws(client)
    client.post(f"/api/v1/workspaces/{ws}/investments", json={
        "investment_name": "Gold", "investment_type": "gold",
        "invested_amount": "20000.00", "purchase_date": "2026-01-01",
    })
    r = client.get(f"/api/v1/workspaces/{ws}/export/investment-portfolio")
    assert r.status_code == 200
    rows = _csv_rows(r.text)
    types = [row["investment_type"] for row in rows]
    assert "gold" in types
    assert "TOTAL" in types


def test_export_isolation(client):
    _register_login(client, "expA@e.com")
    ws_a = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "expB@e.com")
    r = client.get(f"/api/v1/workspaces/{ws_a}/export/income")
    assert r.status_code == 403
