import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.security import hash_password
from app.modules.admin.dependencies import get_current_admin
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace, WorkspaceMember

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


# ------------------------------------------------------------------ #
# Schemas
# ------------------------------------------------------------------ #
class UserAdminOut(BaseModel):
    id: str
    email: str
    full_name: str
    is_active: bool
    is_superadmin: bool
    timezone: str
    currency: str
    created_at: datetime
    workspace_count: int


class WorkspaceAdminOut(BaseModel):
    id: str
    name: str
    type: str
    currency: str
    timezone: str
    owner_email: str
    member_count: int
    created_at: datetime


class ResetPasswordIn(BaseModel):
    new_password: str


class UserListOut(BaseModel):
    total: int
    items: list[UserAdminOut]


class WorkspaceListOut(BaseModel):
    total: int
    items: list[WorkspaceAdminOut]


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #
def _user_out(u: User, db: Session) -> UserAdminOut:
    ws_count = db.query(WorkspaceMember).filter_by(user_id=u.id).count()
    return UserAdminOut(
        id=str(u.id), email=u.email, full_name=u.full_name,
        is_active=u.is_active, is_superadmin=u.is_superadmin,
        timezone=u.timezone, currency=u.currency,
        created_at=u.created_at, workspace_count=ws_count,
    )


def _ws_out(ws: Workspace, db: Session) -> WorkspaceAdminOut:
    owner = db.get(User, ws.owner_id)
    member_count = db.query(WorkspaceMember).filter_by(
        workspace_id=ws.id, status="active"
    ).count()
    return WorkspaceAdminOut(
        id=str(ws.id), name=ws.name, type=ws.type,
        currency=ws.currency, timezone=ws.timezone,
        owner_email=owner.email if owner else "—",
        member_count=member_count, created_at=ws.created_at,
    )


# ------------------------------------------------------------------ #
# User endpoints
# ------------------------------------------------------------------ #
@router.get("/users", response_model=UserListOut)
def list_users(
    search: str = "",
    limit: int = 50,
    offset: int = 0,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if search:
        like = f"%{search}%"
        q = q.filter((User.email.ilike(like)) | (User.full_name.ilike(like)))
    total = q.count()
    users = q.order_by(User.created_at.desc()).offset(offset).limit(limit).all()
    return UserListOut(total=total, items=[_user_out(u, db) for u in users])


@router.get("/users/{user_id}", response_model=UserAdminOut)
def get_user(
    user_id: uuid.UUID,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    u = db.get(User, user_id)
    if not u:
        raise api_error(404, "not_found", "User not found")
    return _user_out(u, db)


@router.patch("/users/{user_id}/activate", response_model=UserAdminOut)
def activate_user(
    user_id: uuid.UUID,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    u = db.get(User, user_id)
    if not u:
        raise api_error(404, "not_found", "User not found")
    if u.id == admin.id:
        raise api_error(400, "self_action", "Cannot modify your own account")
    u.is_active = True
    db.commit()
    db.refresh(u)
    return _user_out(u, db)


@router.patch("/users/{user_id}/deactivate", response_model=UserAdminOut)
def deactivate_user(
    user_id: uuid.UUID,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    u = db.get(User, user_id)
    if not u:
        raise api_error(404, "not_found", "User not found")
    if u.id == admin.id:
        raise api_error(400, "self_action", "Cannot deactivate your own account")
    if u.is_superadmin:
        raise api_error(400, "protected", "Cannot deactivate another superadmin")
    u.is_active = False
    db.commit()
    db.refresh(u)
    return _user_out(u, db)


@router.patch("/users/{user_id}/make-admin", response_model=UserAdminOut)
def make_admin(
    user_id: uuid.UUID,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    u = db.get(User, user_id)
    if not u:
        raise api_error(404, "not_found", "User not found")
    u.is_superadmin = True
    db.commit()
    db.refresh(u)
    return _user_out(u, db)


@router.patch("/users/{user_id}/remove-admin", response_model=UserAdminOut)
def remove_admin(
    user_id: uuid.UUID,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    u = db.get(User, user_id)
    if not u:
        raise api_error(404, "not_found", "User not found")
    if u.id == admin.id:
        raise api_error(400, "self_action", "Cannot remove your own admin role")
    u.is_superadmin = False
    db.commit()
    db.refresh(u)
    return _user_out(u, db)


@router.post("/users/{user_id}/reset-password", status_code=204)
def reset_password(
    user_id: uuid.UUID,
    body: ResetPasswordIn,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    u = db.get(User, user_id)
    if not u:
        raise api_error(404, "not_found", "User not found")
    if len(body.new_password) < 8:
        raise api_error(400, "weak_password", "Password must be at least 8 characters")
    u.password_hash = hash_password(body.new_password)
    db.commit()


# ------------------------------------------------------------------ #
# Workspace endpoints
# ------------------------------------------------------------------ #
@router.get("/workspaces", response_model=WorkspaceListOut)
def list_all_workspaces(
    search: str = "",
    limit: int = 50,
    offset: int = 0,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    q = db.query(Workspace)
    if search:
        q = q.filter(Workspace.name.ilike(f"%{search}%"))
    total = q.count()
    workspaces = q.order_by(Workspace.created_at.desc()).offset(offset).limit(limit).all()
    return WorkspaceListOut(total=total, items=[_ws_out(ws, db) for ws in workspaces])


# ------------------------------------------------------------------ #
# Stats
# ------------------------------------------------------------------ #
class AdminStats(BaseModel):
    total_users: int
    active_users: int
    inactive_users: int
    total_admins: int
    total_workspaces: int
    family_workspaces: int
    personal_workspaces: int


@router.get("/stats", response_model=AdminStats)
def admin_stats(
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    total_users = db.query(User).count()
    active_users = db.query(User).filter_by(is_active=True).count()
    total_admins = db.query(User).filter_by(is_superadmin=True).count()
    total_ws = db.query(Workspace).count()
    family_ws = db.query(Workspace).filter_by(type="family").count()
    return AdminStats(
        total_users=total_users,
        active_users=active_users,
        inactive_users=total_users - active_users,
        total_admins=total_admins,
        total_workspaces=total_ws,
        family_workspaces=family_ws,
        personal_workspaces=total_ws - family_ws,
    )
