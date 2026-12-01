def _register_and_login(client, email):
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "secret123", "full_name": email.split("@")[0]},
    )
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def test_me_requires_auth(client):
    resp = client.get("/api/v1/users/me")
    assert resp.status_code == 401


def test_user_sees_own_workspaces(client):
    _register_and_login(client, "owner@example.com")
    resp = client.get("/api/v1/workspaces")
    assert resp.status_code == 200
    assert len(resp.json()) == 1  # auto personal workspace


def test_workspace_isolation(client):
    # User A registers, gets their workspace id
    _register_and_login(client, "a@example.com")
    a_ws_id = client.get("/api/v1/workspaces").json()[0]["id"]
    client.post("/api/v1/auth/logout")

    # User B cannot access A's workspace
    _register_and_login(client, "b@example.com")
    resp = client.get(f"/api/v1/workspaces/{a_ws_id}")
    assert resp.status_code == 403
