def test_register_creates_user_and_personal_workspace(client, db_session):
    from app.modules.workspaces.models import Workspace, WorkspaceMember

    resp = client.post(
        "/api/v1/auth/register",
        json={"email": "reg@example.com", "password": "secret123", "full_name": "Reg User"},
    )
    assert resp.status_code == 201
    assert resp.json()["email"] == "reg@example.com"

    ws = db_session.query(Workspace).filter_by(type="personal").all()
    assert len(ws) == 1
    members = db_session.query(WorkspaceMember).filter_by(workspace_id=ws[0].id).all()
    assert members[0].role == "owner"
    assert members[0].member_relation == "self"


def test_login_sets_cookie(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "log@example.com", "password": "secret123", "full_name": "Log User"},
    )
    resp = client.post(
        "/api/v1/auth/login", json={"email": "log@example.com", "password": "secret123"}
    )
    assert resp.status_code == 200
    assert "access_token" in resp.cookies


def test_login_wrong_password_rejected(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "wp@example.com", "password": "secret123", "full_name": "WP"},
    )
    resp = client.post(
        "/api/v1/auth/login", json={"email": "wp@example.com", "password": "nope"}
    )
    assert resp.status_code == 401
