def _register_login(client, email):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "secret123", "full_name": email.split("@")[0]},
    )
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws_id(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


def test_self_member_present_after_register(client):
    _register_login(client, "fam@example.com")
    ws = _ws_id(client)
    members = client.get(f"/api/v1/workspaces/{ws}/family-members").json()
    assert any(m["relation"] == "self" for m in members)


def test_create_and_archive_member(client):
    _register_login(client, "fam2@example.com")
    ws = _ws_id(client)
    mid = client.post(
        f"/api/v1/workspaces/{ws}/family-members",
        json={"name": "Spouse", "relation": "spouse"},
    ).json()["id"]
    r = client.post(f"/api/v1/workspaces/{ws}/family-members/{mid}/archive")
    assert r.status_code == 200
    names = [m["name"] for m in client.get(f"/api/v1/workspaces/{ws}/family-members").json()]
    assert "Spouse" not in names


def test_cannot_create_second_self(client):
    _register_login(client, "fam3@example.com")
    ws = _ws_id(client)
    r = client.post(
        f"/api/v1/workspaces/{ws}/family-members", json={"name": "X", "relation": "self"}
    )
    assert r.status_code == 400


def test_family_isolation(client):
    _register_login(client, "a@fam.com")
    a_ws = _ws_id(client)
    client.post("/api/v1/auth/logout")
    _register_login(client, "b@fam.com")
    r = client.get(f"/api/v1/workspaces/{a_ws}/family-members")
    assert r.status_code == 403
