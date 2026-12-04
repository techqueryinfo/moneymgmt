def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_cash_flow_net_and_transfer_excluded(client):
    _register_login(client, "cf@e.com")
    ws = _ws(client)
    cat = client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]
    a = client.post(f"/api/v1/workspaces/{ws}/accounts",
                    json={"name": "A", "account_type": "savings", "opening_balance": "0.00"}).json()["id"]
    b = client.post(f"/api/v1/workspaces/{ws}/accounts",
                    json={"name": "B", "account_type": "savings", "opening_balance": "0.00"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/income",
                json={"name": "Salary", "income_type": "salary", "amount": "5000.00",
                      "status": "received", "account_id": a, "received_date": "2026-12-05"})
    client.post(f"/api/v1/workspaces/{ws}/expenses",
                json={"category_id": cat, "amount": "1200.00", "expense_date": "2026-12-06",
                      "status": "paid", "account_id": a})
    client.post(f"/api/v1/workspaces/{ws}/transfers",
                json={"from_account_id": a, "to_account_id": b, "amount": "1000.00",
                      "transfer_date": "2026-12-07"})
    r = client.get(f"/api/v1/workspaces/{ws}/reports/cash-flow?period_type=month&anchor=2026-12-15").json()
    assert r["income_received"] == "5000.00"
    assert r["expenses_paid"] == "1200.00"
    assert r["net"] == "3800.00"  # transfer not counted


def test_reports_isolation(client):
    _register_login(client, "a@cf.com")
    a_ws = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@cf.com")
    assert client.get(f"/api/v1/workspaces/{a_ws}/reports/cash-flow").status_code == 403


def _account(client, ws, opening="100000.00"):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": "Bank", "account_type": "savings",
                             "opening_balance": opening}).json()["id"]


def test_income_expense_trend_returns_months(client):
    _register_login(client, "trend1@e.com")
    ws = _ws(client)

    r = client.get(f"/api/v1/workspaces/{ws}/reports/income-expense-trend?months=3")
    assert r.status_code == 200
    data = r.json()
    assert len(data["months"]) == 3
    for item in data["months"]:
        assert "month" in item
        assert "income" in item
        assert "expenses" in item
        assert "net" in item


def test_income_expense_trend_clamps_months(client):
    _register_login(client, "trend2@e.com")
    ws = _ws(client)

    r = client.get(f"/api/v1/workspaces/{ws}/reports/income-expense-trend?months=100")
    assert r.status_code == 200
    assert len(r.json()["months"]) == 24


def test_income_expense_trend_months_ordered_ascending(client):
    _register_login(client, "trend3@e.com")
    ws = _ws(client)

    r = client.get(f"/api/v1/workspaces/{ws}/reports/income-expense-trend?months=6")
    months = [item["month"] for item in r.json()["months"]]
    assert months == sorted(months)


def test_loan_summary_empty(client):
    _register_login(client, "loansumm1@e.com")
    ws = _ws(client)

    r = client.get(f"/api/v1/workspaces/{ws}/reports/loan-summary")
    assert r.status_code == 200
    data = r.json()
    assert data["loans"] == []
    assert float(data["total_outstanding"]) == 0


def test_loan_summary_includes_loans(client):
    _register_login(client, "loansumm2@e.com")
    ws = _ws(client)

    client.post(f"/api/v1/workspaces/{ws}/loans", json={
        "lender": "HDFC", "loan_name": "Car Loan",
        "loan_type": "car", "original_principal": "500000.00",
        "current_rate": "9.0", "rate_type": "fixed",
        "tenure_months": 60, "start_date": "2026-01-01",
    })

    r = client.get(f"/api/v1/workspaces/{ws}/reports/loan-summary")
    assert r.status_code == 200
    data = r.json()
    assert len(data["loans"]) == 1
    loan = data["loans"][0]
    assert loan["loan_name"] == "Car Loan"
    assert float(loan["original_principal"]) == 500000.00
    assert float(loan["repayment_pct"]) == 0.0


def test_loan_summary_counts_payments(client):
    _register_login(client, "loansumm3@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "500000.00")

    loan_id = client.post(f"/api/v1/workspaces/{ws}/loans", json={
        "lender": "HDFC", "loan_name": "Personal Loan",
        "loan_type": "personal", "original_principal": "100000.00",
        "current_rate": "12.0", "rate_type": "fixed",
        "tenure_months": 24, "start_date": "2026-01-01",
    }).json()["id"]

    client.post(f"/api/v1/workspaces/{ws}/loans/{loan_id}/payments", json={
        "account_id": acc,
        "payment_date": "2026-02-01",
        "total_amount": "5000.00",
        "principal_amount": "3000.00",
        "interest_amount": "2000.00",
    })

    r = client.get(f"/api/v1/workspaces/{ws}/reports/loan-summary")
    data = r.json()
    loan = data["loans"][0]
    assert float(loan["total_paid"]) == 5000.00
    assert float(loan["principal_paid"]) == 3000.00
    assert float(loan["interest_paid"]) == 2000.00
    assert float(data["total_interest_paid"]) == 2000.00


def test_investment_portfolio_empty(client):
    _register_login(client, "port1@e.com")
    ws = _ws(client)

    r = client.get(f"/api/v1/workspaces/{ws}/reports/investment-portfolio")
    assert r.status_code == 200
    data = r.json()
    assert data["by_type"] == []
    assert float(data["total_invested"]) == 0
    assert float(data["total_gain_loss"]) == 0


def test_investment_portfolio_groups_by_type(client):
    _register_login(client, "port2@e.com")
    ws = _ws(client)

    client.post(f"/api/v1/workspaces/{ws}/investments", json={
        "investment_name": "FD1", "investment_type": "fd",
        "invested_amount": "50000.00", "purchase_date": "2026-01-01",
    })
    client.post(f"/api/v1/workspaces/{ws}/investments", json={
        "investment_name": "Gold Bond", "investment_type": "gold",
        "invested_amount": "20000.00", "purchase_date": "2026-01-01",
    })

    r = client.get(f"/api/v1/workspaces/{ws}/reports/investment-portfolio")
    data = r.json()
    assert float(data["total_invested"]) == 70000.00
    types = {t["investment_type"] for t in data["by_type"]}
    assert "fd" in types
    assert "gold" in types


def test_investment_portfolio_includes_mf(client):
    _register_login(client, "port3@e.com")
    ws = _ws(client)
    acc = _account(client, ws, "100000.00")

    folio_id = client.post(f"/api/v1/workspaces/{ws}/mutual-funds",
                           json={"fund_name": "Axis MF", "fund_type": "equity"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/transactions", json={
        "transaction_date": "2026-01-01", "transaction_type": "purchase",
        "units": "100.0", "nav": "100.0", "amount": "10000.00", "account_id": acc,
    })
    client.post(f"/api/v1/workspaces/{ws}/mutual-funds/{folio_id}/nav",
                json={"nav_date": "2026-11-01", "nav": "120.0"})

    r = client.get(f"/api/v1/workspaces/{ws}/reports/investment-portfolio")
    data = r.json()
    mf = next(t for t in data["by_type"] if t["investment_type"] == "mutual_fund")
    assert float(mf["total_invested"]) == 10000.00
    assert float(mf["total_current_value"]) == 12000.00
    assert float(mf["gain_loss"]) == 2000.00


def test_investment_portfolio_gain_pct(client):
    _register_login(client, "port4@e.com")
    ws = _ws(client)

    inv_id = client.post(f"/api/v1/workspaces/{ws}/investments", json={
        "investment_name": "Stock", "investment_type": "stock",
        "invested_amount": "10000.00", "purchase_date": "2026-01-01",
    }).json()["id"]
    client.patch(f"/api/v1/workspaces/{ws}/investments/{inv_id}",
                 json={"current_value": "12000.00"})

    r = client.get(f"/api/v1/workspaces/{ws}/reports/investment-portfolio")
    data = r.json()
    stock = next(t for t in data["by_type"] if t["investment_type"] == "stock")
    assert float(stock["gain_pct"]) == 20.00
    assert float(data["total_gain_pct"]) == 20.00
