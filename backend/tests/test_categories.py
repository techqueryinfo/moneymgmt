def _register_login(client, email):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "secret123", "full_name": email.split("@")[0]},
    )
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws_id(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_list_has_seeded_defaults(client):
    _register_login(client, "cat@example.com")
    ws = _ws_id(client)
    resp = client.get(f"/api/v1/workspaces/{ws}/categories")
    assert resp.status_code == 200
    assert len(resp.json()) == 19


def test_create_subcategory_and_duplicate_rejected(client):
    _register_login(client, "cat2@example.com")
    ws = _ws_id(client)
    parent = client.get(f"/api/v1/workspaces/{ws}/categories").json()[0]
    r1 = client.post(
        f"/api/v1/workspaces/{ws}/categories",
        json={"name": "Sub A", "parent_id": parent["id"]},
    )
    assert r1.status_code == 201
    r2 = client.post(
        f"/api/v1/workspaces/{ws}/categories",
        json={"name": "Sub A", "parent_id": parent["id"]},
    )
    assert r2.status_code == 409


def test_archive_category(client):
    _register_login(client, "cat3@example.com")
    ws = _ws_id(client)
    cid = client.post(
        f"/api/v1/workspaces/{ws}/categories", json={"name": "Temp"}
    ).json()["id"]
    r = client.post(f"/api/v1/workspaces/{ws}/categories/{cid}/archive")
    assert r.status_code == 200
    assert r.json()["status"] == "archived"
    names = [c["name"] for c in client.get(f"/api/v1/workspaces/{ws}/categories").json()]
    assert "Temp" not in names


def test_category_isolation(client):
    _register_login(client, "a@cat.com")
    a_ws = _ws_id(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@cat.com")
    resp = client.get(f"/api/v1/workspaces/{a_ws}/categories")
    assert resp.status_code == 403
