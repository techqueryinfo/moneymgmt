import uuid

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.documents.service import (
    archive_document,
    get_document,
    get_document_bytes,
    list_documents,
    save_document,
)
from app.modules.users.models import User

router = APIRouter(
    prefix="/api/v1/workspaces/{workspace_id}/documents", tags=["documents"]
)

_ENTITY_TYPES = {"loan", "insurance", "investment", "expense", "account", "mutual_fund", "other"}


def _doc_out(doc):
    return {
        "id": str(doc.id),
        "entity_type": doc.entity_type,
        "entity_id": str(doc.entity_id) if doc.entity_id else None,
        "original_filename": doc.original_filename,
        "mime_type": doc.mime_type,
        "file_size": doc.file_size,
        "status": doc.status,
        "uploaded_by": str(doc.uploaded_by),
        "created_at": doc.created_at.isoformat(),
    }


@router.post("", status_code=201)
async def upload_document(
    workspace_id: uuid.UUID,
    entity_type: str = Query(...),
    entity_id: uuid.UUID | None = Query(default=None),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    if entity_type not in _ENTITY_TYPES:
        raise api_error(400, "invalid_entity_type", f"entity_type must be one of: {', '.join(_ENTITY_TYPES)}")
    doc = await save_document(db, workspace_id, user.id, entity_type, entity_id, file)
    return _doc_out(doc)


@router.get("")
def list_docs(
    workspace_id: uuid.UUID,
    entity_type: str | None = Query(default=None),
    entity_id: uuid.UUID | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    return [_doc_out(d) for d in list_documents(db, workspace_id, entity_type, entity_id)]


@router.get("/{doc_id}/download")
def download_document(
    workspace_id: uuid.UUID,
    doc_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    doc = get_document(db, workspace_id, doc_id)
    if not doc or doc.status == "archived":
        raise api_error(404, "not_found", "Document not found")
    content = get_document_bytes(doc)
    return Response(
        content=content,
        media_type=doc.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{doc.original_filename}"'},
    )


@router.get("/{doc_id}")
def get_doc(
    workspace_id: uuid.UUID,
    doc_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db)
    doc = get_document(db, workspace_id, doc_id)
    if not doc:
        raise api_error(404, "not_found", "Document not found")
    return _doc_out(doc)


@router.delete("/{doc_id}", status_code=204)
def archive_doc(
    workspace_id: uuid.UUID,
    doc_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_workspace_access(workspace_id, user, db, min_role="member")
    doc = get_document(db, workspace_id, doc_id)
    if not doc:
        raise api_error(404, "not_found", "Document not found")
    archive_document(db, doc)
