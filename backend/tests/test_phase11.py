"""Phase 11 tests: audit log, additional reports, spending insights, CSV import, documents."""
import datetime
import io


def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def _account(client, ws):
    return client.post(f"/api/v1/workspaces/{ws}/accounts",
                       json={"name": "Main", "account_type": "savings", "opening_balance": "0"}).json()["id"]


def _cat(client, ws):
    return client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]


# ─── Audit Log ───────────────────────────────────────────────────────────────

def test_audit_log_returns_list(client):
    _register_login(client, "audit1@example.com")
    ws = _ws(client)
    # Create a loan to generate audit entries
    client.post(f"/api/v1/workspaces/{ws}/loans", json={
        "loan_name": "Test Loan", "lender": "Bank", "loan_type": "personal",
        "original_principal": "10000", "current_rate": "10", "rate_type": "fixed",
        "tenure_months": 12, "start_date": "2024-01-01",
    })
    r = client.get(f"/api/v1/workspaces/{ws}/audit-log")
    assert r.status_code == 200
    data = r.json()
    assert "items" in data
    assert "total" in data
    assert isinstance(data["items"], list)


def test_audit_log_filter_by_entity_type(client):
    _register_login(client, "audit2@example.com")
    ws = _ws(client)
    client.post(f"/api/v1/workspaces/{ws}/loans", json={
        "loan_name": "Filter Test", "lender": "Bank", "loan_type": "home",
        "original_principal": "50000", "current_rate": "8", "rate_type": "fixed",
        "tenure_months": 60, "start_date": "2024-01-01",
    })
    r = client.get(f"/api/v1/workspaces/{ws}/audit-log?entity_type=loan")
    assert r.status_code == 200
    items = r.json()["items"]
    assert all(item["entity_type"] == "loan" for item in items)


def test_audit_log_isolation(client):
    _register_login(client, "auditA@example.com")
    ws_a = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "auditB@example.com")
    r = client.get(f"/api/v1/workspaces/{ws_a}/audit-log")
    assert r.status_code == 403


# ─── Budget vs Actual ────────────────────────────────────────────────────────

def test_budget_vs_actual_empty(client):
    _register_login(client, "bva1@example.com")
    ws = _ws(client)
    r = client.get(f"/api/v1/workspaces/{ws}/reports/budget-vs-actual")
    assert r.status_code == 200
    assert r.json()["budgets"] == []


def test_budget_vs_actual_with_budget(client):
    _register_login(client, "bva2@example.com")
    ws = _ws(client)
    acc = _account(client, ws)
    cat = _cat(client, ws)
    today = datetime.date.today()
    period_start = today.replace(day=1).isoformat()
    client.post(f"/api/v1/workspaces/{ws}/budgets", json={
        "name": "Monthly", "period_type": "month", "period_start": period_start,
        "overall_limit": "10000",
        "categories": [{"category_id": cat, "limit_amount": "5000"}],
    })
    client.post(f"/api/v1/workspaces/{ws}/expenses", json={
        "category_id": cat, "amount": "2000", "expense_date": today.isoformat(),
        "status": "paid", "account_id": acc,
    })
    r = client.get(f"/api/v1/workspaces/{ws}/reports/budget-vs-actual")
    assert r.status_code == 200
    data = r.json()
    assert len(data["budgets"]) == 1
    assert data["budgets"][0]["budget_name"] == "Monthly"
    assert float(data["budgets"][0]["overall"]["actual"]) == 2000.0


# ─── Net Worth Trend ─────────────────────────────────────────────────────────

def test_net_worth_trend(client):
    _register_login(client, "nwt1@example.com")
    ws = _ws(client)
    r = client.get(f"/api/v1/workspaces/{ws}/reports/net-worth-trend?months=3")
    assert r.status_code == 200
    data = r.json()
    assert "points" in data
    assert len(data["points"]) == 3
    assert "month" in data["points"][0]
    assert "net_worth" in data["points"][0]


# ─── Spending Insights ───────────────────────────────────────────────────────

def test_spending_insights(client):
    _register_login(client, "ins1@example.com")
    ws = _ws(client)
    r = client.get(f"/api/v1/workspaces/{ws}/insights/spending")
    assert r.status_code == 200
    data = r.json()
    assert "savings_rate" in data
    assert "top_categories" in data
    assert "trend" in data
    assert len(data["trend"]) == 6
    assert "unusual_spend_flag" in data


# ─── CSV Import ──────────────────────────────────────────────────────────────

def test_import_income_dry_run(client):
    _register_login(client, "imp1@example.com")
    ws = _ws(client)
    csv_data = "name,income_type,amount,status,received_date\nSalary,salary,50000,received,2026-11-01\n"
    r = client.post(
        f"/api/v1/workspaces/{ws}/import/income?dry_run=true",
        files={"file": ("income.csv", io.BytesIO(csv_data.encode()), "text/csv")},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["imported"] == 0
    assert data["errors"] == []
    assert len(data["preview"]) == 1


def test_import_income_actual(client):
    _register_login(client, "imp2@example.com")
    ws = _ws(client)
    csv_data = "name,income_type,amount,status\nSalary Nov,salary,45000,expected\nFreelance,freelance,10000,expected\n"
    r = client.post(
        f"/api/v1/workspaces/{ws}/import/income",
        files={"file": ("income.csv", io.BytesIO(csv_data.encode()), "text/csv")},
    )
    assert r.status_code == 200
    assert r.json()["imported"] == 2
    assert r.json()["errors"] == []


def test_import_income_validation_error(client):
    _register_login(client, "imp3@example.com")
    ws = _ws(client)
    csv_data = "name,income_type,amount\n,salary,50000\nFoo,bad_type,100\n"
    r = client.post(
        f"/api/v1/workspaces/{ws}/import/income",
        files={"file": ("income.csv", io.BytesIO(csv_data.encode()), "text/csv")},
    )
    assert r.status_code == 200
    assert len(r.json()["errors"]) >= 1
    assert r.json()["imported"] == 0


def test_import_expenses_actual(client):
    _register_login(client, "imp4@example.com")
    ws = _ws(client)
    cat = _cat(client, ws)
    csv_data = f"category_id,amount,expense_date,status\n{cat},500,2026-11-01,planned\n{cat},300,2026-11-02,planned\n"
    r = client.post(
        f"/api/v1/workspaces/{ws}/import/expenses",
        files={"file": ("expenses.csv", io.BytesIO(csv_data.encode()), "text/csv")},
    )
    assert r.status_code == 200
    assert r.json()["imported"] == 2


def test_import_mf_transactions(client):
    _register_login(client, "imp5@example.com")
    ws = _ws(client)
    folio_id = client.post(f"/api/v1/workspaces/{ws}/mutual-funds",
                           json={"fund_name": "Test Fund", "fund_type": "equity"}).json()["id"]
    csv_data = "transaction_type,amount,units,nav,transaction_date\npurchase,10000,100,100,2026-01-01\n"
    r = client.post(
        f"/api/v1/workspaces/{ws}/import/mf-transactions/{folio_id}",
        files={"file": ("mf.csv", io.BytesIO(csv_data.encode()), "text/csv")},
    )
    assert r.status_code == 200
    assert r.json()["imported"] == 1


# ─── Documents ───────────────────────────────────────────────────────────────

def test_document_upload_and_list(client):
    _register_login(client, "doc1@example.com")
    ws = _ws(client)
    pdf_content = b"%PDF-1.4 fake pdf content"
    r = client.post(
        f"/api/v1/workspaces/{ws}/documents?entity_type=other",
        files={"file": ("test.pdf", io.BytesIO(pdf_content), "application/pdf")},
    )
    assert r.status_code == 201
    doc = r.json()
    assert doc["original_filename"] == "test.pdf"
    assert doc["entity_type"] == "other"
    assert doc["mime_type"] == "application/pdf"

    list_r = client.get(f"/api/v1/workspaces/{ws}/documents")
    assert list_r.status_code == 200
    assert any(d["id"] == doc["id"] for d in list_r.json())


def test_document_download(client):
    _register_login(client, "doc2@example.com")
    ws = _ws(client)
    content = b"fake pdf bytes"
    r = client.post(
        f"/api/v1/workspaces/{ws}/documents?entity_type=other",
        files={"file": ("receipt.pdf", io.BytesIO(content), "application/pdf")},
    )
    doc_id = r.json()["id"]
    dl = client.get(f"/api/v1/workspaces/{ws}/documents/{doc_id}/download")
    assert dl.status_code == 200
    assert dl.content == content


def test_document_archive(client):
    _register_login(client, "doc3@example.com")
    ws = _ws(client)
    r = client.post(
        f"/api/v1/workspaces/{ws}/documents?entity_type=loan",
        files={"file": ("loan.pdf", io.BytesIO(b"data"), "application/pdf")},
    )
    doc_id = r.json()["id"]
    del_r = client.delete(f"/api/v1/workspaces/{ws}/documents/{doc_id}")
    assert del_r.status_code == 204
    # Archived doc should not download
    dl = client.get(f"/api/v1/workspaces/{ws}/documents/{doc_id}/download")
    assert dl.status_code == 404


def test_document_invalid_type_rejected(client):
    _register_login(client, "doc4@example.com")
    ws = _ws(client)
    r = client.post(
        f"/api/v1/workspaces/{ws}/documents?entity_type=other",
        files={"file": ("script.sh", io.BytesIO(b"#!/bin/bash"), "application/x-sh")},
    )
    assert r.status_code == 400


def test_document_isolation(client):
    _register_login(client, "docA@example.com")
    ws_a = _ws(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "docB@example.com")
    r = client.get(f"/api/v1/workspaces/{ws_a}/documents")
    assert r.status_code == 403
