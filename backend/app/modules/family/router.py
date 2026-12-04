import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.family.models import FamilyMember
from app.modules.family.repository import get_member, list_members
from app.modules.family.schemas import (
    FamilyMemberCreateIn,
    FamilyMemberOut,
    FamilyMemberUpdateIn,
    MemberSummaryOut,
)
from app.modules.family.summary import member_summary
from app.modules.users.models import User

router = APIRouter(
    prefix="/api/v1/workspaces/{workspace_id}/family-members", tags=["family"]
)


def _out(m: FamilyMember) -> FamilyMemberOut:
    return FamilyMemberOut(
        id=str(m.id),
        name=m.name,
        relation=m.relation,
        status=m.status,
        user_id=str(m.user_id) if m.user_id else None,
    )


@router.get("", response_model=list[FamilyMemberOut])
def list_(
    workspace_id: uuid.UUID,
    include_archived: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return [_out(m) for m in list_members(db, workspace_id, include_archived)]


@router.post("", response_model=FamilyMemberOut, status_code=201)
def create(
    workspace_id: uuid.UUID,
    body: FamilyMemberCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    if body.relation == "self":
        raise api_error(400, "self_reserved", "The 'self' member is created automatically")
    m = FamilyMember(workspace_id=workspace_id, name=body.name, relation=body.relation)
    db.add(m)
    db.commit()
    db.refresh(m)
    return _out(m)


@router.get("/{member_id}/summary", response_model=MemberSummaryOut)
def summary(
    workspace_id: uuid.UUID,
    member_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    m = get_member(db, workspace_id, member_id)
    if m is None:
        raise api_error(404, "not_found", "Family member not found")
    return member_summary(db, workspace_id, member_id)


@router.get("/{member_id}", response_model=FamilyMemberOut)
def detail(
    workspace_id: uuid.UUID,
    member_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    m = get_member(db, workspace_id, member_id)
    if m is None:
        raise api_error(404, "not_found", "Family member not found")
    return _out(m)


@router.patch("/{member_id}", response_model=FamilyMemberOut)
def update(
    workspace_id: uuid.UUID,
    member_id: uuid.UUID,
    body: FamilyMemberUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    m = get_member(db, workspace_id, member_id)
    if m is None:
        raise api_error(404, "not_found", "Family member not found")
    if body.relation == "self" and m.relation != "self":
        raise api_error(400, "self_reserved", "Cannot change a member to 'self'")
    if body.name is not None:
        m.name = body.name
    if body.relation is not None:
        m.relation = body.relation
    db.commit()
    db.refresh(m)
    return _out(m)


@router.post("/{member_id}/archive", response_model=FamilyMemberOut)
def archive(
    workspace_id: uuid.UUID,
    member_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    m = get_member(db, workspace_id, member_id)
    if m is None:
        raise api_error(404, "not_found", "Family member not found")
    if m.relation == "self":
        raise api_error(400, "cannot_archive_self", "The 'self' member cannot be archived")
    m.status = "archived"
    db.commit()
    db.refresh(m)
    return _out(m)
