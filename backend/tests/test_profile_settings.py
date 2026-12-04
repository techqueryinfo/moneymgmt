def _register_login(client, email, name="Test User"):
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "secret123", "full_name": name})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def _ws(client):
    return client.get("/api/v1/workspaces").json()[0]["id"]


# --- User profile ---

def test_update_full_name(client):
    _register_login(client, "prof1@e.com", "Old Name")
    r = client.patch("/api/v1/users/me", json={"full_name": "New Name"})
    assert r.status_code == 200
    assert r.json()["full_name"] == "New Name"


def test_update_timezone(client):
    _register_login(client, "prof2@e.com")
    r = client.patch("/api/v1/users/me", json={"timezone": "America/New_York"})
    assert r.status_code == 200
    assert r.json()["timezone"] == "America/New_York"


def test_update_currency(client):
    _register_login(client, "prof3@e.com")
    r = client.patch("/api/v1/users/me", json={"currency": "USD"})
    assert r.status_code == 200
    assert r.json()["currency"] == "USD"


def test_partial_update_leaves_other_fields_unchanged(client):
    _register_login(client, "prof4@e.com", "Keep Name")
    client.patch("/api/v1/users/me", json={"timezone": "UTC"})
    r = client.get("/api/v1/users/me")
    assert r.json()["full_name"] == "Keep Name"
    assert r.json()["timezone"] == "UTC"


# --- Change password ---

def test_change_password_success(client):
    _register_login(client, "pwd1@e.com")
    r = client.post("/api/v1/users/me/change-password",
                    json={"current_password": "secret123", "new_password": "newpass456"})
    assert r.status_code == 204

    # Old password no longer works
    client.post("/api/v1/auth/logout")
    r = client.post("/api/v1/auth/login", json={"email": "pwd1@e.com", "password": "secret123"})
    assert r.status_code == 401

    # New password works
    r = client.post("/api/v1/auth/login", json={"email": "pwd1@e.com", "password": "newpass456"})
    assert r.status_code == 200


def test_change_password_wrong_current(client):
    _register_login(client, "pwd2@e.com")
    r = client.post("/api/v1/users/me/change-password",
                    json={"current_password": "wrongpass", "new_password": "newpass456"})
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "wrong_password"


def test_change_password_same_as_current(client):
    _register_login(client, "pwd3@e.com")
    r = client.post("/api/v1/users/me/change-password",
                    json={"current_password": "secret123", "new_password": "secret123"})
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "same_password"


def test_change_password_too_short(client):
    _register_login(client, "pwd4@e.com")
    r = client.post("/api/v1/users/me/change-password",
                    json={"current_password": "secret123", "new_password": "short"})
    assert r.status_code == 422


# --- Workspace settings ---

def test_update_workspace_name(client):
    _register_login(client, "ws1@e.com")
    ws_id = _ws(client)
    r = client.patch(f"/api/v1/workspaces/{ws_id}", json={"name": "My Family Budget"})
    assert r.status_code == 200
    assert r.json()["name"] == "My Family Budget"


def test_update_workspace_currency(client):
    _register_login(client, "ws2@e.com")
    ws_id = _ws(client)
    r = client.patch(f"/api/v1/workspaces/{ws_id}", json={"currency": "USD"})
    assert r.status_code == 200
    assert r.json()["currency"] == "USD"


def test_update_workspace_timezone(client):
    _register_login(client, "ws3@e.com")
    ws_id = _ws(client)
    r = client.patch(f"/api/v1/workspaces/{ws_id}", json={"timezone": "Europe/London"})
    assert r.status_code == 200
    assert r.json()["timezone"] == "Europe/London"


def test_update_workspace_non_member_forbidden(client):
    _register_login(client, "wsA@e.com")
    ws_id = _ws(client)
    client.post("/api/v1/auth/logout")

    _register_login(client, "wsB@e.com")
    r = client.patch(f"/api/v1/workspaces/{ws_id}", json={"name": "Hack"})
    assert r.status_code == 403
