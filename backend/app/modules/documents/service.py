import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import api_error
from app.modules.documents.models import Document

_ALLOWED_MIME = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif",
    "text/csv",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel",
}
_ALLOWED_EXT = {".pdf", ".jpg", ".jpeg", ".png", ".webp", ".gif", ".csv", ".xlsx", ".xls"}
_MAX_SIZE = 10 * 1024 * 1024  # 10 MB

STORAGE_ROOT = Path(getattr(settings, "document_storage_path", "/var/www/html/moneymgmt/storage/documents"))


def _storage_path() -> Path:
    STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
    return STORAGE_ROOT


def _validate_file(filename: str, content_type: str, size: int) -> None:
    ext = Path(filename).suffix.lower()
    if ext not in _ALLOWED_EXT:
        raise api_error(400, "invalid_file_type", f"File type '{ext}' is not allowed")
    if content_type not in _ALLOWED_MIME:
        raise api_error(400, "invalid_mime_type", f"MIME type '{content_type}' is not allowed")
    if size > _MAX_SIZE:
        raise api_error(413, "file_too_large", "File must be under 10 MB")


async def save_document(
    db: Session,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    entity_type: str,
    entity_id: uuid.UUID | None,
    file: UploadFile,
) -> Document:
    content = await file.read()
    _validate_file(file.filename or "upload", file.content_type or "", len(content))

    ext = Path(file.filename or "upload").suffix.lower()
    stored_name = f"{uuid.uuid4()}{ext}"
    dest = _storage_path() / stored_name
    dest.write_bytes(content)

    doc = Document(
        workspace_id=workspace_id,
        uploaded_by=user_id,
        entity_type=entity_type,
        entity_id=entity_id,
        original_filename=file.filename or stored_name,
        stored_filename=stored_name,
        mime_type=file.content_type or "application/octet-stream",
        file_size=len(content),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def list_documents(
    db: Session,
    workspace_id: uuid.UUID,
    entity_type: str | None = None,
    entity_id: uuid.UUID | None = None,
) -> list[Document]:
    q = db.query(Document).filter_by(workspace_id=workspace_id, status="active")
    if entity_type:
        q = q.filter(Document.entity_type == entity_type)
    if entity_id:
        q = q.filter(Document.entity_id == entity_id)
    return q.order_by(Document.created_at.desc()).all()


def get_document(db: Session, workspace_id: uuid.UUID, doc_id: uuid.UUID) -> Document | None:
    return db.query(Document).filter_by(id=doc_id, workspace_id=workspace_id).first()


def get_document_bytes(doc: Document) -> bytes:
    path = _storage_path() / doc.stored_filename
    if not path.exists():
        raise api_error(404, "file_missing", "Document file not found on disk")
    return path.read_bytes()


def archive_document(db: Session, doc: Document) -> Document:
    doc.status = "archived"
    db.commit()
    db.refresh(doc)
    return doc
