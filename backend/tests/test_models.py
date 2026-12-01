import uuid

from app.modules.users.models import User
from app.modules.workspaces.models import Workspace, WorkspaceMember


def test_create_user_and_workspace_membership(db_session):
    user = User(email="a@example.com", password_hash="x", full_name="A")
    db_session.add(user)
    db_session.flush()

    ws = Workspace(name="Personal", type="personal", owner_id=user.id)
    db_session.add(ws)
    db_session.flush()

    member = WorkspaceMember(
        workspace_id=ws.id, user_id=user.id, role="owner", member_relation="self"
    )
    db_session.add(member)
    db_session.flush()

    assert isinstance(user.id, uuid.UUID)
    assert member.role == "owner"
    assert ws.currency == "INR"
