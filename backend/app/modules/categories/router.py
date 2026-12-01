import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.categories.models import ExpenseCategory
from app.modules.categories.repository import get_category, list_categories, name_exists
from app.modules.categories.schemas import CategoryCreateIn, CategoryOut, CategoryUpdateIn
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/categories", tags=["categories"])


def _out(c: ExpenseCategory) -> CategoryOut:
    return CategoryOut(
        id=str(c.id),
        name=c.name,
        parent_id=str(c.parent_id) if c.parent_id else None,
        is_default=c.is_default,
        status=c.status,
    )


@router.get("", response_model=list[CategoryOut])
def list_(
    workspace_id: uuid.UUID,
    include_archived: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return [_out(c) for c in list_categories(db, workspace_id, include_archived)]


@router.post("", response_model=CategoryOut, status_code=201)
def create(
    workspace_id: uuid.UUID,
    body: CategoryCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    parent_uuid = uuid.UUID(body.parent_id) if body.parent_id else None
    if parent_uuid and get_category(db, workspace_id, parent_uuid) is None:
        raise api_error(400, "invalid_parent", "Parent category not found")
    if name_exists(db, workspace_id, parent_uuid, body.name):
        raise api_error(409, "duplicate_category", "A category with this name already exists here")
    cat = ExpenseCategory(workspace_id=workspace_id, name=body.name, parent_id=parent_uuid)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return _out(cat)


@router.patch("/{category_id}", response_model=CategoryOut)
def update(
    workspace_id: uuid.UUID,
    category_id: uuid.UUID,
    body: CategoryUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    cat = get_category(db, workspace_id, category_id)
    if cat is None:
        raise api_error(404, "not_found", "Category not found")
    if body.name is not None:
        cat.name = body.name
    if body.parent_id is not None:
        cat.parent_id = uuid.UUID(body.parent_id) if body.parent_id else None
    db.commit()
    db.refresh(cat)
    return _out(cat)


@router.post("/{category_id}/archive", response_model=CategoryOut)
def archive(
    workspace_id: uuid.UUID,
    category_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    cat = get_category(db, workspace_id, category_id)
    if cat is None:
        raise api_error(404, "not_found", "Category not found")
    cat.status = "archived"
    db.commit()
    db.refresh(cat)
    return _out(cat)
