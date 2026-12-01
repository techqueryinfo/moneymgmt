# Aggregates all SQLAlchemy models so Base.metadata is fully populated.
from app.modules.users.models import User  # noqa: F401
from app.modules.workspaces.models import (  # noqa: F401
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
)
