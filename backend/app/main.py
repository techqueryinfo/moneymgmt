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


# Routers (registered as modules are implemented)
from app.modules.accounts.router import router as accounts_router  # noqa: E402
from app.modules.auth.router import router as auth_router  # noqa: E402
from app.modules.budgets.router import router as budgets_router  # noqa: E402
from app.modules.categories.router import router as categories_router  # noqa: E402
from app.modules.dashboard.router import router as dashboard_router  # noqa: E402
from app.modules.expenses.router import router as expenses_router  # noqa: E402
from app.modules.family.router import router as family_router  # noqa: E402
from app.modules.income.router import router as income_router  # noqa: E402
from app.modules.income.router import sources_router as income_sources_router  # noqa: E402
from app.modules.reports.router import router as reports_router  # noqa: E402
from app.modules.transfers.router import router as transfers_router  # noqa: E402
from app.modules.users.router import router as users_router  # noqa: E402
from app.modules.workspaces.router import router as workspaces_router  # noqa: E402
from app.modules.loans.router import router as loans_router  # noqa: E402
from app.modules.insurance.router import router as insurance_router  # noqa: E402
from app.modules.mutual_funds.router import router as mutual_funds_router  # noqa: E402
from app.modules.investments.router import router as investments_router  # noqa: E402
from app.modules.savings_goals.router import router as savings_goals_router  # noqa: E402
from app.modules.net_worth.router import router as net_worth_router  # noqa: E402
from app.modules.calendar.router import router as calendar_router  # noqa: E402
from app.modules.export.router import router as export_router  # noqa: E402
from app.modules.audit.router import router as audit_router  # noqa: E402
from app.modules.documents.router import router as documents_router  # noqa: E402
from app.modules.import_csv.router import router as import_router  # noqa: E402
from app.modules.insights.router import router as insights_router  # noqa: E402
from app.modules.notifications.router import router as notifications_router  # noqa: E402
from app.modules.admin.router import router as admin_router  # noqa: E402

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(workspaces_router)
app.include_router(categories_router)
app.include_router(family_router)
app.include_router(accounts_router)
app.include_router(income_router)
app.include_router(income_sources_router)
app.include_router(expenses_router)
app.include_router(transfers_router)
app.include_router(budgets_router)
app.include_router(reports_router)
app.include_router(dashboard_router)
app.include_router(loans_router)
app.include_router(insurance_router)
app.include_router(mutual_funds_router)
app.include_router(investments_router)
app.include_router(savings_goals_router)
app.include_router(net_worth_router)
app.include_router(calendar_router)
app.include_router(export_router)
app.include_router(notifications_router)
app.include_router(audit_router)
app.include_router(documents_router)
app.include_router(import_router)
app.include_router(insights_router)
app.include_router(admin_router)
