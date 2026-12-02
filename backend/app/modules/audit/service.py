import uuid

from sqlalchemy.orm import Session

from app.modules.audit.models import AuditLog


def record_audit(
    db: Session,
    workspace_id: uuid.UUID,
    actor_user_id,
    entity_type: str,
    entity_id,
    action: str,
    changes: dict,
) -> None:
    """Append an audit row. Flush-only; the caller commits."""
    db.add(
        AuditLog(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            changes=changes or {},
        )
    )
    db.flush()
