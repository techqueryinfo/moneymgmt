def _register_login(client, email):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_category_totals_still_works_after_refactor(client):
    _register_login(client, "agg@e.com")
    ws = _ws(client)
    cat = client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]["id"]
    acc = client.post(f"/api/v1/workspaces/{ws}/accounts",
                      json={"name": "A", "account_type": "savings", "opening_balance": "1000.00"}).json()["id"]
    client.post(f"/api/v1/workspaces/{ws}/expenses",
                json={"category_id": cat, "amount": "120.00", "expense_date": "2026-12-10",
                      "status": "paid", "account_id": acc})
    totals = client.get(f"/api/v1/workspaces/{ws}/expenses/category-totals?month=2026-12").json()
    assert any(t["category_id"] == cat and t["total"] == "120.00" for t in totals)
