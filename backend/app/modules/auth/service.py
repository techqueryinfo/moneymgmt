from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.core.security import hash_password, verify_password
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace, WorkspaceMember


def register_user(db: Session, email: str, password: str, full_name: str) -> User:
    existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if existing is not None:
        raise api_error(409, "email_taken", "An account with this email already exists")

    user = User(email=email, password_hash=hash_password(password), full_name=full_name)
    db.add(user)
    db.flush()

    ws = Workspace(name=f"{full_name}'s Personal", type="personal", owner_id=user.id)
    db.add(ws)
    db.flush()

    member = WorkspaceMember(
        workspace_id=ws.id, user_id=user.id, role="owner", member_relation="self"
    )
    db.add(member)
    db.flush()

    from app.modules.categories.service import seed_default_categories
    from app.modules.family.service import create_self_member

    seed_default_categories(db, ws.id)
    create_self_member(db, ws.id, user, member)

    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None or not verify_password(password, user.password_hash):
        raise api_error(401, "invalid_credentials", "Incorrect email or password")
    return user
