# Family Money Manager — Phase 0 Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stand up a running, verified foundation — JS-only Next.js frontend, FastAPI backend, local PostgreSQL, Alembic migrations, JWT auth, and the identity + workspace data model — plus a one-command `script.sh` launcher.

**Architecture:** Modular monolith. Monorepo with separate `backend/` (FastAPI, domain modules) and `frontend/` (Next.js App Router, JavaScript only) folders. Auth via JWT in httpOnly cookies. Workspace authorization enforced in the backend on every data-access path.

**Tech Stack:** Backend — Python 3, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, psycopg2, passlib[bcrypt], python-jose, pytest. Frontend — Next.js (App Router), React (JS/JSX), Tailwind, TanStack Query, React Hook Form, Zod, Vitest + React Testing Library.

## Global Constraints

- **NO TypeScript anywhere.** Frontend uses `.js`/`.jsx` only. No `tsconfig.json`, no TS deps, no `.ts`/`.tsx`.
- Default currency `INR`, timezone `Asia/Kolkata`, date format DD-MM-YYYY.
- All workspace-owned tables carry `id` (UUID), `workspace_id` (where applicable), `created_at`, `updated_at`.
- Money columns (future tables): `NUMERIC(18,2)`; Python `Decimal` for calculations.
- Never trust a browser-supplied `workspace_id` — check membership + permission in the backend.
- Never store passwords/tokens in logs or audit records.
- `.env.example` holds placeholders only; real secrets stay in local `.env` (gitignored).
- Local dev DB: `DATABASE_URL=postgresql://admin:m2n1shlko@localhost:5432/moneymgmt`.
- Migrations via Alembic; no automatic production table creation.
- Keep routes thin: routes validate + call services; services hold business rules; repositories do DB access.

---

### Task 1: Repo scaffolding, docs, and .gitignore

**Files:**
- Create: `.gitignore`
- Create: `.env.example`
- Create: `PROJECT_PLAN.md`
- Create: `ARCHITECTURE.md`
- Create: `README.md`

- [ ] **Step 1: Write `.gitignore`**

```gitignore
# Python
backend/.venv/
__pycache__/
*.pyc
.pytest_cache/
# Node / Next
frontend/node_modules/
frontend/.next/
frontend/out/
# Env & secrets
.env
*.local
# OS
.DS_Store
```

- [ ] **Step 2: Write `.env.example`** (placeholders only)

```bash
# Backend
DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/moneymgmt
TEST_DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/moneymgmt_test
JWT_SECRET=change-me-to-a-long-random-string
JWT_ACCESS_MINUTES=30
JWT_REFRESH_DAYS=7
CORS_ORIGINS=http://localhost:3000
ENVIRONMENT=development

# Frontend
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

- [ ] **Step 3: Write `PROJECT_PLAN.md`** — list the 5 phases from the spec, mark Phase 0 in progress, and add an "Assumptions" section (no Docker/Redis/Celery in Phase 0; invitation emails deferred).

- [ ] **Step 4: Write `ARCHITECTURE.md`** — document module boundaries (auth/users/workspaces), data ownership (workspace_id scoping), auth (JWT httpOnly cookies), authorization (`require_workspace_access`), and financial data rules (Decimal, NUMERIC, no fabricated values).

- [ ] **Step 5: Write `README.md`** — prerequisites (Python 3.11+, Node 18+, PostgreSQL), setup, and the run commands (point to `./script.sh`).

- [ ] **Step 6: Commit**

```bash
git add .gitignore .env.example PROJECT_PLAN.md ARCHITECTURE.md README.md
git commit -m "docs: add Phase 0 scaffolding, env example, and project docs"
```

---

### Task 2: Backend app skeleton, config, and health check

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`, `backend/app/main.py`
- Create: `backend/app/core/__init__.py`, `backend/app/core/config.py`, `backend/app/core/database.py`, `backend/app/core/exceptions.py`
- Create: `backend/app/shared/__init__.py`
- Create: `backend/tests/__init__.py`, `backend/tests/conftest.py`, `backend/tests/test_health.py`
- Create: `backend/pytest.ini`

**Interfaces:**
- Produces: `app.core.config.settings` (attrs: `database_url`, `test_database_url`, `jwt_secret`, `jwt_access_minutes`, `jwt_refresh_days`, `cors_origins` (list), `environment`).
- Produces: `app.core.database.Base` (DeclarativeBase), `app.core.database.engine`, `app.core.database.SessionLocal`, `app.core.database.get_db` (FastAPI dependency yielding a `Session`).
- Produces: FastAPI app at `app.main.app` with `GET /health`.

- [ ] **Step 1: Write `backend/requirements.txt`**

```
fastapi==0.115.5
uvicorn[standard]==0.32.1
sqlalchemy==2.0.36
alembic==1.14.0
pydantic==2.10.3
pydantic-settings==2.6.1
psycopg2-binary==2.9.10
passlib[bcrypt]==1.7.4
python-jose[cryptography]==3.3.0
python-multipart==0.0.17
pytest==8.3.4
httpx==0.28.1
```

- [ ] **Step 2: Write `backend/app/core/config.py`**

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://admin:m2n1shlko@localhost:5432/moneymgmt"
    test_database_url: str = "postgresql://admin:m2n1shlko@localhost:5432/moneymgmt_test"
    jwt_secret: str = "change-me"
    jwt_access_minutes: int = 30
    jwt_refresh_days: int = 7
    cors_origins: str = "http://localhost:3000"
    environment: str = "development"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
```

- [ ] **Step 3: Write `backend/app/core/database.py`**

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 4: Write `backend/app/core/exceptions.py`**

```python
from fastapi import HTTPException


def api_error(status_code: int, code: str, message: str, fields: dict | None = None):
    return HTTPException(
        status_code=status_code,
        detail={"code": code, "message": message, "fields": fields or {}},
    )
```

- [ ] **Step 5: Write the failing test `backend/tests/test_health.py`**

```python
def test_health_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] is True
```

- [ ] **Step 6: Write `backend/tests/conftest.py`** (test DB + client fixtures)

```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app

engine = create_engine(settings.test_database_url, future=True)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@pytest.fixture(scope="session", autouse=True)
def _setup_db():
    import app.models  # noqa: F401  (ensures all models are registered)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session):
    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
```

- [ ] **Step 7: Write `backend/app/main.py`**

```python
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db

app = FastAPI(title="Family Money Manager API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return {"status": "ok", "database": db_ok}
```

- [ ] **Step 8: Create empty `backend/app/models.py`** with a comment placeholder (models added in Task 3; `conftest` imports it).

```python
# Aggregates all SQLAlchemy models so Base.metadata is fully populated.
# Model modules are imported here as they are created.
```

- [ ] **Step 9: Write `backend/pytest.ini`**

```ini
[pytest]
pythonpath = .
testpaths = tests
```

- [ ] **Step 10: Run the test to verify it passes** (requires `createdb moneymgmt_test` first)

Run: `cd backend && pip install -r requirements.txt && pytest tests/test_health.py -v`
Expected: PASS

- [ ] **Step 11: Commit**

```bash
git add backend/
git commit -m "feat(backend): FastAPI skeleton, config, database, health check"
```

---

### Task 3: Identity + workspace models and Alembic migration

**Files:**
- Create: `backend/app/modules/__init__.py`
- Create: `backend/app/modules/users/__init__.py`, `backend/app/modules/users/models.py`
- Create: `backend/app/modules/workspaces/__init__.py`, `backend/app/modules/workspaces/models.py`
- Modify: `backend/app/models.py`
- Create: `backend/alembic.ini`, `backend/migrations/env.py`, `backend/migrations/script.py.mako`, `backend/migrations/versions/` (dir)
- Create: `backend/tests/test_models.py`

**Interfaces:**
- Produces: `app.modules.users.models.User` (columns: `id: UUID`, `email: str`, `password_hash: str`, `full_name: str`, `timezone: str`, `currency: str`, `is_active: bool`, `created_at`, `updated_at`).
- Produces: `app.modules.workspaces.models.Workspace` (`id`, `name`, `type`, `owner_id`, `currency`, `timezone`, `created_at`, `updated_at`), `WorkspaceMember` (`id`, `workspace_id`, `user_id`, `role`, `member_relation`, `status`, timestamps; unique (`workspace_id`,`user_id`)), `WorkspaceInvitation` (`id`, `workspace_id`, `email`, `role`, `token`, `status`, `expires_at`, `created_at`).

- [ ] **Step 1: Write `backend/app/modules/users/models.py`**

```python
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
```

- [ ] **Step 2: Write `backend/app/modules/workspaces/models.py`**

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(16), default="personal", nullable=False)  # personal|family
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class WorkspaceMember(Base):
    __tablename__ = "workspace_members"
    __table_args__ = (UniqueConstraint("workspace_id", "user_id", name="uq_workspace_user"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), index=True, nullable=False)
    role: Mapped[str] = mapped_column(String(16), default="member", nullable=False)  # owner|admin|member|viewer
    member_relation: Mapped[str] = mapped_column(String(16), default="self", nullable=False)  # self|spouse|child|parent|other
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)  # active|invited|removed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class WorkspaceInvitation(Base):
    __tablename__ = "workspace_invitations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("workspaces.id"), index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(16), default="member", nullable=False)
    token: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)  # pending|accepted|expired
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

- [ ] **Step 3: Update `backend/app/models.py`** to import all models

```python
# Aggregates all SQLAlchemy models so Base.metadata is fully populated.
from app.modules.users.models import User  # noqa: F401
from app.modules.workspaces.models import (  # noqa: F401
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
)
```

- [ ] **Step 4: Write `backend/alembic.ini`** (standard; set script_location = migrations, leave sqlalchemy.url blank — supplied in env.py)

```ini
[alembic]
script_location = migrations
prepend_sys_path = .

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

- [ ] **Step 5: Write `backend/migrations/env.py`**

```python
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import settings
from app.core.database import Base
import app.models  # noqa: F401  (registers all models)

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url)
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=settings.database_url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 6: Write `backend/migrations/script.py.mako`** (standard Alembic template)

```mako
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}
"""
from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

revision = ${repr(up_revision)}
down_revision = ${repr(down_revision)}
branch_labels = ${repr(branch_labels)}
depends_on = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
```

- [ ] **Step 7: Generate the migration**

Run: `cd backend && mkdir -p migrations/versions && alembic revision --autogenerate -m "phase0 identity and workspace tables"`
Expected: a new file under `migrations/versions/` creating users, workspaces, workspace_members, workspace_invitations.

- [ ] **Step 8: Write the test `backend/tests/test_models.py`**

```python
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

    member = WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner", member_relation="self")
    db_session.add(member)
    db_session.flush()

    assert isinstance(user.id, uuid.UUID)
    assert member.role == "owner"
    assert ws.currency == "INR"
```

- [ ] **Step 9: Run the test**

Run: `cd backend && pytest tests/test_models.py -v`
Expected: PASS

- [ ] **Step 10: Apply migration to the dev DB**

Run: `cd backend && alembic upgrade head`
Expected: tables created in `moneymgmt`.

- [ ] **Step 11: Commit**

```bash
git add backend/
git commit -m "feat(backend): identity and workspace models with Alembic migration"
```

---

### Task 4: Security helpers (password hashing + JWT)

**Files:**
- Create: `backend/app/core/security.py`
- Create: `backend/tests/test_security.py`

**Interfaces:**
- Produces: `hash_password(raw: str) -> str`, `verify_password(raw: str, hashed: str) -> bool`.
- Produces: `create_access_token(subject: str) -> str`, `create_refresh_token(subject: str) -> str`, `decode_token(token: str) -> dict` (returns payload with `sub`, `type`, `exp`; raises `app.core.exceptions.api_error(401, ...)` on invalid/expired).

- [ ] **Step 1: Write the failing test `backend/tests/test_security.py`**

```python
import pytest

from app.core.security import (
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    h = hash_password("secret123")
    assert h != "secret123"
    assert verify_password("secret123", h) is True
    assert verify_password("wrong", h) is False


def test_access_token_roundtrip():
    token = create_access_token("user-id-1")
    payload = decode_token(token)
    assert payload["sub"] == "user-id-1"
    assert payload["type"] == "access"


def test_decode_invalid_token_raises():
    with pytest.raises(Exception):
        decode_token("not-a-token")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pytest tests/test_security.py -v`
Expected: FAIL (module not found).

- [ ] **Step 3: Write `backend/app/core/security.py`**

```python
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.core.exceptions import api_error

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
_ALGO = "HS256"


def hash_password(raw: str) -> str:
    return _pwd.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    return _pwd.verify(raw, hashed)


def _create_token(subject: str, token_type: str, delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": subject, "type": token_type, "iat": now, "exp": now + delta}
    return jwt.encode(payload, settings.jwt_secret, algorithm=_ALGO)


def create_access_token(subject: str) -> str:
    return _create_token(subject, "access", timedelta(minutes=settings.jwt_access_minutes))


def create_refresh_token(subject: str) -> str:
    return _create_token(subject, "refresh", timedelta(days=settings.jwt_refresh_days))


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[_ALGO])
    except JWTError:
        raise api_error(401, "invalid_token", "Invalid or expired token")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && pytest tests/test_security.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/core/security.py backend/tests/test_security.py
git commit -m "feat(backend): password hashing and JWT helpers"
```

---

### Task 5: Auth dependencies + workspace permission guard

**Files:**
- Create: `backend/app/modules/auth/__init__.py`, `backend/app/modules/auth/dependencies.py`
- Create: `backend/app/core/permissions.py`

**Interfaces:**
- Consumes: `decode_token` (Task 4), `User` / `WorkspaceMember` models (Task 3), `get_db` (Task 2).
- Produces: `get_current_user(request, db) -> User` dependency — reads `access_token` cookie, decodes, loads user; raises 401 if missing/invalid.
- Produces: `require_workspace_access(workspace_id, user, db, *, min_role="viewer") -> WorkspaceMember` — loads active membership; raises 403 if none or role insufficient. Role order: `viewer < member < admin < owner`.

- [ ] **Step 1: Write `backend/app/modules/auth/dependencies.py`**

```python
import uuid

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.security import decode_token
from app.modules.users.models import User


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get("access_token")
    if not token:
        raise api_error(401, "not_authenticated", "Authentication required")
    payload = decode_token(token)
    if payload.get("type") != "access":
        raise api_error(401, "invalid_token", "Invalid token type")
    user = db.get(User, uuid.UUID(payload["sub"]))
    if user is None or not user.is_active:
        raise api_error(401, "user_not_found", "User not found or inactive")
    return user
```

- [ ] **Step 2: Write `backend/app/core/permissions.py`**

```python
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.users.models import User
from app.modules.workspaces.models import WorkspaceMember

_ROLE_ORDER = {"viewer": 0, "member": 1, "admin": 2, "owner": 3}


def require_workspace_access(
    workspace_id: uuid.UUID, user: User, db: Session, *, min_role: str = "viewer"
) -> WorkspaceMember:
    member = db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id,
            WorkspaceMember.status == "active",
        )
    ).scalar_one_or_none()
    if member is None:
        raise api_error(403, "forbidden", "You do not have access to this workspace")
    if _ROLE_ORDER[member.role] < _ROLE_ORDER[min_role]:
        raise api_error(403, "insufficient_role", "Insufficient permissions")
    return member
```

- [ ] **Step 3: Commit** (tested via Task 6/7 endpoint tests)

```bash
git add backend/app/modules/auth/ backend/app/core/permissions.py
git commit -m "feat(backend): auth dependency and workspace permission guard"
```

---

### Task 6: Auth module — register, login, refresh, logout

**Files:**
- Create: `backend/app/modules/auth/schemas.py`, `backend/app/modules/auth/service.py`, `backend/app/modules/auth/router.py`
- Create: `backend/app/modules/workspaces/repository.py`
- Modify: `backend/app/main.py` (include auth router)
- Create: `backend/tests/test_auth.py`

**Interfaces:**
- Consumes: `hash_password`, `verify_password`, `create_access_token`, `create_refresh_token` (Task 4); `User` (Task 3); `Workspace`, `WorkspaceMember` (Task 3); `get_db` (Task 2).
- Produces: `POST /api/v1/auth/register` (body: email, password, full_name) → creates user + personal workspace, returns `{id, email, full_name}`; `POST /api/v1/auth/login` → sets `access_token`+`refresh_token` cookies, returns user; `POST /api/v1/auth/refresh` → rotates access cookie; `POST /api/v1/auth/logout` → clears cookies.
- Produces: `auth.service.register_user(db, email, password, full_name) -> User` (also creates default personal workspace + owner membership).

- [ ] **Step 1: Write `backend/app/modules/auth/schemas.py`**

```python
from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    timezone: str
    currency: str
```

- [ ] **Step 2: Write `backend/app/modules/auth/service.py`**

```python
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

    db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner", member_relation="self"))
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None or not verify_password(password, user.password_hash):
        raise api_error(401, "invalid_credentials", "Incorrect email or password")
    return user
```

- [ ] **Step 3: Write `backend/app/modules/workspaces/repository.py`** (used by Task 7)

```python
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.workspaces.models import Workspace, WorkspaceMember


def list_workspaces_for_user(db: Session, user_id: uuid.UUID) -> list[Workspace]:
    rows = db.execute(
        select(Workspace)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(WorkspaceMember.user_id == user_id, WorkspaceMember.status == "active")
    ).scalars().all()
    return list(rows)
```

- [ ] **Step 4: Write `backend/app/modules/auth/router.py`**

```python
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.modules.auth.schemas import LoginIn, RegisterIn, UserOut
from app.modules.auth.service import authenticate, register_user

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

_SECURE = settings.environment == "production"


def _set_auth_cookies(response: Response, user_id: str):
    response.set_cookie("access_token", create_access_token(user_id), httponly=True,
                        samesite="lax", secure=_SECURE, max_age=settings.jwt_access_minutes * 60)
    response.set_cookie("refresh_token", create_refresh_token(user_id), httponly=True,
                        samesite="lax", secure=_SECURE, max_age=settings.jwt_refresh_days * 86400)


def _user_out(user) -> UserOut:
    return UserOut(id=str(user.id), email=user.email, full_name=user.full_name,
                   timezone=user.timezone, currency=user.currency)


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    user = register_user(db, body.email, body.password, body.full_name)
    return _user_out(user)


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = authenticate(db, body.email, body.password)
    _set_auth_cookies(response, str(user.id))
    return _user_out(user)


@router.post("/refresh")
def refresh(response: Response, db: Session = Depends(get_db), refresh_token: str | None = None):
    pass  # replaced below in Step 5
```

- [ ] **Step 5: Replace the `refresh` and add `logout` in `router.py`** (use the request cookie, not a query param)

```python
from fastapi import Request


@router.post("/refresh")
def refresh(request: Request, response: Response):
    token = request.cookies.get("refresh_token")
    if not token:
        raise api_error(401, "not_authenticated", "No refresh token")
    payload = decode_token(token)
    if payload.get("type") != "refresh":
        raise api_error(401, "invalid_token", "Invalid token type")
    response.set_cookie("access_token", create_access_token(payload["sub"]), httponly=True,
                        samesite="lax", secure=_SECURE, max_age=settings.jwt_access_minutes * 60)
    return {"status": "refreshed"}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return {"status": "logged_out"}
```

(Delete the stub `refresh` from Step 4 so only this version remains.)

- [ ] **Step 6: Include the router in `backend/app/main.py`**

Add after the CORS middleware block:

```python
from app.modules.auth.router import router as auth_router

app.include_router(auth_router)
```

- [ ] **Step 7: Write the test `backend/tests/test_auth.py`**

```python
def test_register_creates_user_and_personal_workspace(client, db_session):
    from app.modules.workspaces.models import Workspace, WorkspaceMember

    resp = client.post("/api/v1/auth/register", json={
        "email": "reg@example.com", "password": "secret123", "full_name": "Reg User"})
    assert resp.status_code == 201
    assert resp.json()["email"] == "reg@example.com"

    ws = db_session.query(Workspace).filter_by(type="personal").all()
    assert len(ws) == 1
    members = db_session.query(WorkspaceMember).filter_by(workspace_id=ws[0].id).all()
    assert members[0].role == "owner"
    assert members[0].member_relation == "self"


def test_login_sets_cookie(client):
    client.post("/api/v1/auth/register", json={
        "email": "log@example.com", "password": "secret123", "full_name": "Log User"})
    resp = client.post("/api/v1/auth/login", json={
        "email": "log@example.com", "password": "secret123"})
    assert resp.status_code == 200
    assert "access_token" in resp.cookies


def test_login_wrong_password_rejected(client):
    client.post("/api/v1/auth/register", json={
        "email": "wp@example.com", "password": "secret123", "full_name": "WP"})
    resp = client.post("/api/v1/auth/login", json={
        "email": "wp@example.com", "password": "nope"})
    assert resp.status_code == 401
```

- [ ] **Step 8: Run the tests**

Run: `cd backend && pytest tests/test_auth.py -v`
Expected: PASS (3 tests)

- [ ] **Step 9: Commit**

```bash
git add backend/
git commit -m "feat(backend): auth endpoints (register, login, refresh, logout)"
```

---

### Task 7: Users & workspaces endpoints + isolation test

**Files:**
- Create: `backend/app/modules/users/router.py`
- Create: `backend/app/modules/workspaces/__init__.py` (if missing), `backend/app/modules/workspaces/schemas.py`, `backend/app/modules/workspaces/service.py`, `backend/app/modules/workspaces/router.py`
- Modify: `backend/app/main.py` (include routers)
- Create: `backend/tests/test_workspaces.py`

**Interfaces:**
- Consumes: `get_current_user` (Task 5), `require_workspace_access` (Task 5), `list_workspaces_for_user` (Task 6), `Workspace`/`WorkspaceMember` (Task 3).
- Produces: `GET /api/v1/users/me` → current user; `GET /api/v1/workspaces` → user's workspaces; `POST /api/v1/workspaces` (body: name, type) → create workspace + owner membership; `GET /api/v1/workspaces/{id}` → detail, 403 if not a member.

- [ ] **Step 1: Write `backend/app/modules/users/router.py`**

```python
from fastapi import APIRouter, Depends

from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import UserOut
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return UserOut(id=str(user.id), email=user.email, full_name=user.full_name,
                   timezone=user.timezone, currency=user.currency)
```

- [ ] **Step 2: Write `backend/app/modules/workspaces/schemas.py`**

```python
from pydantic import BaseModel, Field


class WorkspaceCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    type: str = Field(default="family", pattern="^(personal|family)$")


class WorkspaceOut(BaseModel):
    id: str
    name: str
    type: str
    currency: str
    timezone: str
```

- [ ] **Step 3: Write `backend/app/modules/workspaces/service.py`**

```python
from sqlalchemy.orm import Session

from app.modules.users.models import User
from app.modules.workspaces.models import Workspace, WorkspaceMember


def create_workspace(db: Session, user: User, name: str, ws_type: str) -> Workspace:
    ws = Workspace(name=name, type=ws_type, owner_id=user.id,
                   currency=user.currency, timezone=user.timezone)
    db.add(ws)
    db.flush()
    db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner", member_relation="self"))
    db.commit()
    db.refresh(ws)
    return ws
```

- [ ] **Step 4: Write `backend/app/modules/workspaces/router.py`**

```python
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_workspace_access
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace
from app.modules.workspaces.repository import list_workspaces_for_user
from app.modules.workspaces.schemas import WorkspaceCreateIn, WorkspaceOut
from app.modules.workspaces.service import create_workspace

router = APIRouter(prefix="/api/v1/workspaces", tags=["workspaces"])


def _out(ws: Workspace) -> WorkspaceOut:
    return WorkspaceOut(id=str(ws.id), name=ws.name, type=ws.type,
                        currency=ws.currency, timezone=ws.timezone)


@router.get("", response_model=list[WorkspaceOut])
def list_workspaces(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [_out(w) for w in list_workspaces_for_user(db, user.id)]


@router.post("", response_model=WorkspaceOut, status_code=201)
def create(body: WorkspaceCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _out(create_workspace(db, user, body.name, body.type))


@router.get("/{workspace_id}", response_model=WorkspaceOut)
def detail(workspace_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    ws = db.get(Workspace, workspace_id)
    return _out(ws)
```

- [ ] **Step 5: Include both routers in `backend/app/main.py`**

```python
from app.modules.users.router import router as users_router
from app.modules.workspaces.router import router as workspaces_router

app.include_router(users_router)
app.include_router(workspaces_router)
```

- [ ] **Step 6: Write the isolation test `backend/tests/test_workspaces.py`**

```python
def _register_and_login(client, email):
    client.post("/api/v1/auth/register", json={
        "email": email, "password": "secret123", "full_name": email.split("@")[0]})
    client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})


def test_me_requires_auth(client):
    resp = client.get("/api/v1/users/me")
    assert resp.status_code == 401


def test_user_sees_own_workspaces(client):
    _register_and_login(client, "owner@example.com")
    resp = client.get("/api/v1/workspaces")
    assert resp.status_code == 200
    assert len(resp.json()) == 1  # auto personal workspace


def test_workspace_isolation(client):
    # User A registers, gets their workspace id
    _register_and_login(client, "a@example.com")
    a_ws_id = client.get("/api/v1/workspaces").json()[0]["id"]
    client.post("/api/v1/auth/logout")

    # User B cannot access A's workspace
    _register_and_login(client, "b@example.com")
    resp = client.get(f"/api/v1/workspaces/{a_ws_id}")
    assert resp.status_code == 403
```

- [ ] **Step 7: Run all backend tests**

Run: `cd backend && pytest -v`
Expected: all PASS

- [ ] **Step 8: Commit**

```bash
git add backend/
git commit -m "feat(backend): users/me and workspaces endpoints with isolation test"
```

---

### Task 8: Next.js app scaffold (JavaScript only) + Tailwind + providers

**Files:**
- Create: `frontend/package.json`, `frontend/jsconfig.json`, `frontend/next.config.mjs`, `frontend/postcss.config.mjs`, `frontend/tailwind.config.js`
- Create: `frontend/app/layout.js`, `frontend/app/page.js`, `frontend/app/globals.css`
- Create: `frontend/providers/query-provider.js`
- Create: `frontend/lib/constants.js`, `frontend/lib/utils.js`

**Interfaces:**
- Produces: a runnable Next.js dev server on port 3000; `QueryProvider` wrapping the app; `lib/constants.js` exporting `API_BASE_URL`; `lib/utils.js` exporting `formatINR(amount)`.

- [ ] **Step 1: Write `frontend/package.json`** (no TypeScript deps)

```json
{
  "name": "family-money-manager-frontend",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "test": "vitest run"
  },
  "dependencies": {
    "next": "14.2.18",
    "react": "18.3.1",
    "react-dom": "18.3.1",
    "@tanstack/react-query": "5.62.7",
    "react-hook-form": "7.54.1",
    "@hookform/resolvers": "3.9.1",
    "zod": "3.24.1",
    "zustand": "5.0.2",
    "recharts": "2.14.1",
    "lucide-react": "0.468.0",
    "clsx": "2.1.1",
    "tailwind-merge": "2.5.5"
  },
  "devDependencies": {
    "tailwindcss": "3.4.17",
    "postcss": "8.4.49",
    "autoprefixer": "10.4.20",
    "vitest": "2.1.8",
    "@testing-library/react": "16.1.0",
    "@testing-library/jest-dom": "6.6.3",
    "jsdom": "25.0.1",
    "@vitejs/plugin-react": "4.3.4"
  }
}
```

- [ ] **Step 2: Write `frontend/jsconfig.json`** (path alias, NO tsconfig)

```json
{
  "compilerOptions": {
    "baseUrl": ".",
    "paths": { "@/*": ["./*"] }
  }
}
```

- [ ] **Step 3: Write `frontend/next.config.mjs`**

```javascript
/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
};

export default nextConfig;
```

- [ ] **Step 4: Write `frontend/postcss.config.mjs`**

```javascript
export default {
  plugins: { tailwindcss: {}, autoprefixer: {} },
};
```

- [ ] **Step 5: Write `frontend/tailwind.config.js`**

```javascript
/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,jsx}",
    "./components/**/*.{js,jsx}",
    "./features/**/*.{js,jsx}",
  ],
  theme: {
    extend: {
      colors: {
        positive: "#16a34a",
        negative: "#dc2626",
        warning: "#d97706",
      },
    },
  },
  plugins: [],
};
```

- [ ] **Step 6: Write `frontend/app/globals.css`**

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

body {
  @apply bg-neutral-50 text-neutral-900;
}
```

- [ ] **Step 7: Write `frontend/lib/constants.js`**

```javascript
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
```

- [ ] **Step 8: Write `frontend/lib/utils.js`** (Indian number formatting)

```javascript
import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

export function formatINR(amount) {
  const n = Number(amount || 0);
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(n);
}
```

- [ ] **Step 9: Write `frontend/providers/query-provider.js`**

```javascript
"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

export default function QueryProvider({ children }) {
  const [client] = useState(() => new QueryClient());
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
```

- [ ] **Step 10: Write `frontend/app/layout.js`**

```javascript
import "./globals.css";
import QueryProvider from "@/providers/query-provider";

export const metadata = {
  title: "Family Money Manager",
  description: "Manage family income, expenses, loans and investments",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <QueryProvider>{children}</QueryProvider>
      </body>
    </html>
  );
}
```

- [ ] **Step 11: Write `frontend/app/page.js`** (landing → link to login)

```javascript
import Link from "next/link";

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 p-8">
      <h1 className="text-3xl font-semibold">Family Money Manager</h1>
      <p className="text-neutral-600">Track income, expenses, loans and investments.</p>
      <div className="flex gap-4">
        <Link href="/login" className="rounded bg-neutral-900 px-5 py-2 text-white">Sign in</Link>
        <Link href="/register" className="rounded border border-neutral-300 px-5 py-2">Create account</Link>
      </div>
    </main>
  );
}
```

- [ ] **Step 12: Verify the app builds/runs**

Run: `cd frontend && npm install && npm run build`
Expected: build succeeds with no TypeScript involved.

- [ ] **Step 13: Commit**

```bash
git add frontend/
git commit -m "feat(frontend): Next.js JS-only scaffold with Tailwind and providers"
```

---

### Task 9: API client, auth flow pages, and dashboard shell

**Files:**
- Create: `frontend/lib/api-client.js`
- Create: `frontend/hooks/use-auth.js`
- Create: `frontend/app/(auth)/login/page.js`, `frontend/app/(auth)/register/page.js`, `frontend/app/(auth)/forgot-password/page.js`
- Create: `frontend/app/(dashboard)/layout.js`, `frontend/app/(dashboard)/dashboard/page.js`
- Create: `frontend/features/auth/schemas.js`
- Create: `frontend/vitest.config.js`, `frontend/test/setup.js`, `frontend/features/auth/schemas.test.js`

**Interfaces:**
- Consumes: `API_BASE_URL` (Task 8); backend auth endpoints (Tasks 6–7).
- Produces: `apiFetch(path, options)` — fetch wrapper with `credentials: 'include'` + auto refresh-on-401-once; `useMe()` TanStack Query hook; `loginSchema`/`registerSchema` Zod schemas.

- [ ] **Step 1: Write `frontend/lib/api-client.js`**

```javascript
import { API_BASE_URL } from "@/lib/constants";

async function raw(path, options = {}) {
  return fetch(`${API_BASE_URL}${path}`, {
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
}

export async function apiFetch(path, options = {}) {
  let resp = await raw(path, options);

  if (resp.status === 401 && !path.includes("/auth/")) {
    const refresh = await raw("/api/v1/auth/refresh", { method: "POST" });
    if (refresh.ok) {
      resp = await raw(path, options);
    }
  }

  if (!resp.ok) {
    let detail = { code: "error", message: "Request failed" };
    try {
      detail = (await resp.json()).detail || detail;
    } catch (_) {}
    const err = new Error(detail.message);
    err.detail = detail;
    err.status = resp.status;
    throw err;
  }

  if (resp.status === 204) return null;
  return resp.json();
}
```

- [ ] **Step 2: Write `frontend/features/auth/schemas.js`**

```javascript
import { z } from "zod";

export const loginSchema = z.object({
  email: z.string().email("Enter a valid email"),
  password: z.string().min(8, "Password must be at least 8 characters"),
});

export const registerSchema = loginSchema.extend({
  full_name: z.string().min(1, "Name is required"),
});
```

- [ ] **Step 3: Write `frontend/vitest.config.js`**

```javascript
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import path from "node:path";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./test/setup.js"],
  },
  resolve: {
    alias: { "@": path.resolve(__dirname, ".") },
  },
});
```

- [ ] **Step 4: Write `frontend/test/setup.js`**

```javascript
import "@testing-library/jest-dom/vitest";
```

- [ ] **Step 5: Write the failing test `frontend/features/auth/schemas.test.js`**

```javascript
import { describe, expect, it } from "vitest";
import { loginSchema, registerSchema } from "@/features/auth/schemas";

describe("auth schemas", () => {
  it("rejects a bad email", () => {
    const r = loginSchema.safeParse({ email: "nope", password: "secret123" });
    expect(r.success).toBe(false);
  });

  it("rejects a short password", () => {
    const r = loginSchema.safeParse({ email: "a@b.com", password: "123" });
    expect(r.success).toBe(false);
  });

  it("accepts valid login", () => {
    const r = loginSchema.safeParse({ email: "a@b.com", password: "secret123" });
    expect(r.success).toBe(true);
  });

  it("register requires full_name", () => {
    const r = registerSchema.safeParse({ email: "a@b.com", password: "secret123" });
    expect(r.success).toBe(false);
  });
});
```

- [ ] **Step 6: Run the test**

Run: `cd frontend && npm test`
Expected: PASS (4 tests)

- [ ] **Step 7: Write `frontend/hooks/use-auth.js`**

```javascript
"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api-client";

export function useMe() {
  return useQuery({
    queryKey: ["me"],
    queryFn: () => apiFetch("/api/v1/users/me"),
    retry: false,
  });
}

export function useLogin() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body) =>
      apiFetch("/api/v1/auth/login", { method: "POST", body: JSON.stringify(body) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["me"] }),
  });
}

export function useRegister() {
  return useMutation({
    mutationFn: (body) =>
      apiFetch("/api/v1/auth/register", { method: "POST", body: JSON.stringify(body) }),
  });
}

export function useLogout() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => apiFetch("/api/v1/auth/logout", { method: "POST" }),
    onSuccess: () => qc.clear(),
  });
}
```

- [ ] **Step 8: Write `frontend/app/(auth)/login/page.js`**

```javascript
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { loginSchema } from "@/features/auth/schemas";
import { useLogin } from "@/hooks/use-auth";

export default function LoginPage() {
  const router = useRouter();
  const login = useLogin();
  const { register, handleSubmit, formState: { errors } } =
    useForm({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (data) => {
    await login.mutateAsync(data);
    router.push("/dashboard");
  };

  return (
    <main className="mx-auto flex min-h-screen max-w-sm flex-col justify-center gap-4 p-6">
      <h1 className="text-2xl font-semibold">Sign in</h1>
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-3">
        <input {...register("email")} placeholder="Email" className="rounded border p-2" />
        {errors.email && <span className="text-sm text-negative">{errors.email.message}</span>}
        <input {...register("password")} type="password" placeholder="Password" className="rounded border p-2" />
        {errors.password && <span className="text-sm text-negative">{errors.password.message}</span>}
        {login.isError && <span className="text-sm text-negative">{login.error.message}</span>}
        <button disabled={login.isPending} className="rounded bg-neutral-900 p-2 text-white">
          {login.isPending ? "Signing in..." : "Sign in"}
        </button>
      </form>
      <a href="/register" className="text-sm text-neutral-600">Create an account</a>
    </main>
  );
}
```

- [ ] **Step 9: Write `frontend/app/(auth)/register/page.js`**

```javascript
"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { registerSchema } from "@/features/auth/schemas";
import { useRegister } from "@/hooks/use-auth";

export default function RegisterPage() {
  const router = useRouter();
  const signup = useRegister();
  const { register, handleSubmit, formState: { errors } } =
    useForm({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (data) => {
    await signup.mutateAsync(data);
    router.push("/login");
  };

  return (
    <main className="mx-auto flex min-h-screen max-w-sm flex-col justify-center gap-4 p-6">
      <h1 className="text-2xl font-semibold">Create account</h1>
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-3">
        <input {...register("full_name")} placeholder="Full name" className="rounded border p-2" />
        {errors.full_name && <span className="text-sm text-negative">{errors.full_name.message}</span>}
        <input {...register("email")} placeholder="Email" className="rounded border p-2" />
        {errors.email && <span className="text-sm text-negative">{errors.email.message}</span>}
        <input {...register("password")} type="password" placeholder="Password" className="rounded border p-2" />
        {errors.password && <span className="text-sm text-negative">{errors.password.message}</span>}
        {signup.isError && <span className="text-sm text-negative">{signup.error.message}</span>}
        <button disabled={signup.isPending} className="rounded bg-neutral-900 p-2 text-white">
          {signup.isPending ? "Creating..." : "Create account"}
        </button>
      </form>
      <a href="/login" className="text-sm text-neutral-600">Back to sign in</a>
    </main>
  );
}
```

- [ ] **Step 10: Write `frontend/app/(auth)/forgot-password/page.js`** (placeholder for later phase)

```javascript
export default function ForgotPasswordPage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-sm flex-col justify-center gap-4 p-6">
      <h1 className="text-2xl font-semibold">Reset password</h1>
      <p className="text-neutral-600">Password reset will be available in a later update.</p>
      <a href="/login" className="text-sm text-neutral-600">Back to sign in</a>
    </main>
  );
}
```

- [ ] **Step 11: Write `frontend/app/(dashboard)/layout.js`** (sidebar shell + auth gate)

```javascript
"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useMe, useLogout } from "@/hooks/use-auth";

const NAV = [
  "Dashboard", "Income", "Expenses", "Budgets", "Accounts", "Loans & EMI",
  "Insurance & LIC", "Investments", "Mutual Funds & SIP", "Savings Goals",
  "Net Worth", "Calendar & Reminders", "Reports", "Documents",
  "Family Members", "Settings",
];

export default function DashboardLayout({ children }) {
  const router = useRouter();
  const { data: me, isError, isLoading } = useMe();
  const logout = useLogout();

  useEffect(() => {
    if (isError) router.push("/login");
  }, [isError, router]);

  if (isLoading) return <div className="p-8 text-neutral-500">Loading...</div>;
  if (!me) return null;

  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-60 flex-col border-r bg-white p-4 md:flex">
        <h2 className="mb-4 font-semibold">Family Money Manager</h2>
        <nav className="flex flex-col gap-1 text-sm">
          {NAV.map((item) => (
            <span key={item} className="rounded px-2 py-1 text-neutral-700 hover:bg-neutral-100">{item}</span>
          ))}
        </nav>
      </aside>
      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b bg-white p-4">
          <span className="text-sm text-neutral-600">{me.full_name}</span>
          <button onClick={() => logout.mutate()} className="text-sm text-neutral-600">Sign out</button>
        </header>
        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
```

- [ ] **Step 12: Write `frontend/app/(dashboard)/dashboard/page.js`** (Phase 0 placeholder)

```javascript
"use client";

import { useMe } from "@/hooks/use-auth";

export default function DashboardPage() {
  const { data: me } = useMe();
  return (
    <div>
      <h1 className="text-2xl font-semibold">Welcome{me ? `, ${me.full_name}` : ""}</h1>
      <p className="mt-2 text-neutral-600">
        Your financial dashboard will appear here. Phase 1 adds income, expenses and budgets.
      </p>
    </div>
  );
}
```

- [ ] **Step 13: Run frontend tests and build**

Run: `cd frontend && npm test && npm run build`
Expected: tests PASS, build succeeds.

- [ ] **Step 14: Commit**

```bash
git add frontend/
git commit -m "feat(frontend): api client, auth pages, dashboard shell with auth gate"
```

---

### Task 10: One-command launcher `script.sh`

**Files:**
- Create: `script.sh`
- Modify: `README.md` (document `./script.sh`)

**Interfaces:**
- Produces: `./script.sh` — creates databases if missing, sets up backend venv + deps, runs migrations, installs frontend deps, and starts both backend (uvicorn :8000) and frontend (next dev :3000) together; Ctrl-C stops both.

- [ ] **Step 1: Write `script.sh`**

```bash
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DB_URL="${DATABASE_URL:-postgresql://admin:m2n1shlko@localhost:5432/moneymgmt}"

echo "==> Family Money Manager launcher"

# 1. Ensure databases exist (ignore errors if they already do)
echo "==> Ensuring PostgreSQL databases exist"
createdb moneymgmt 2>/dev/null || echo "   moneymgmt already exists (ok)"
createdb moneymgmt_test 2>/dev/null || echo "   moneymgmt_test already exists (ok)"

# 2. Backend setup
echo "==> Setting up backend"
cd "$ROOT/backend"
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt
echo "==> Running migrations"
alembic upgrade head

# 3. Start backend in background
echo "==> Starting backend on http://localhost:8000"
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

# 4. Frontend setup + start
echo "==> Setting up frontend"
cd "$ROOT/frontend"
if [ ! -d "node_modules" ]; then
  npm install
fi
echo "==> Starting frontend on http://localhost:3000"
npm run dev &
FRONTEND_PID=$!

# 5. Clean shutdown on Ctrl-C
trap 'echo "==> Stopping..."; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true; exit 0' INT TERM

echo "==> Both services running. Press Ctrl-C to stop."
wait
```

- [ ] **Step 2: Make it executable**

Run: `chmod +x script.sh`

- [ ] **Step 3: Update `README.md`** — add a "Quick start" section:

```markdown
## Quick start

Prerequisites: Python 3.11+, Node 18+, PostgreSQL running locally, and a
`.env` created from `.env.example`.

```bash
cp .env.example .env   # then edit DATABASE_URL etc.
./script.sh
```

This creates the databases (if missing), installs dependencies, runs
migrations, and starts both the backend (http://localhost:8000) and
frontend (http://localhost:3000). Press Ctrl-C to stop both.
```

- [ ] **Step 4: Verify the launcher** (smoke test — start, hit health, stop)

Run: `./script.sh &` then after ~20s `curl -s http://localhost:8000/health` → expect `{"status":"ok","database":true}`, then stop with `kill %1`.

- [ ] **Step 5: Commit**

```bash
git add script.sh README.md
git commit -m "feat: one-command launcher script.sh"
```

---

## Self-Review

**Spec coverage (Phase 0 scope — spec §27 Phase 0 & §28 First execution task):**
- Repository structure → Task 1, 2, 8 ✓
- PostgreSQL → Tasks 2, 3 (local, no Docker per user decision) ✓
- FastAPI setup → Task 2 ✓
- Next.js JavaScript-only setup → Task 8 (jsconfig, no tsconfig, .js/.jsx only) ✓
- Environment configuration → Task 1 (.env.example), Task 2 (Settings) ✓
- Logging and error handling → Task 2 (exceptions.py, api_error envelope) ✓
- Database migrations (Alembic) → Task 3 ✓
- Authentication → Tasks 4, 5, 6 (JWT httpOnly cookies) ✓
- Workspace and permissions → Tasks 3, 5, 7 (require_workspace_access) ✓
- CI test commands → documented (pytest / npm test) in README (Task 1) ✓
- PROJECT_PLAN.md, ARCHITECTURE.md, .env.example → Task 1 ✓
- Basic tests (backend + frontend) → Tasks 2, 3, 4, 6, 7, 9 ✓
- Workspace isolation test (spec §26 flow 12) → Task 7 ✓
- Document run commands + one-command start → Task 10 ✓
- Redis/Celery/Docker/MinIO → intentionally out of scope per user decision (noted in spec §7 Out of Scope) ✓

**Placeholder scan:** The `forgot-password` page and dashboard body are intentional Phase 0 placeholders (feature arrives later), not plan placeholders — all code is complete and runnable. No TBD/TODO in implementation steps. ✓

**Type/name consistency:** `settings`, `Base`, `get_db`, `get_current_user`, `require_workspace_access`, `register_user`, `authenticate`, `create_workspace`, `list_workspaces_for_user`, `apiFetch`, `useMe/useLogin/useRegister/useLogout`, `loginSchema/registerSchema` — all defined before use and referenced consistently across tasks. Cookie names `access_token`/`refresh_token` consistent between backend (Task 6) and client refresh logic (Task 9). ✓
