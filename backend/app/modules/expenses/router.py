import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import api_error
from app.core.permissions import require_workspace_access
from app.modules.accounts.repository import get_account
from app.modules.auth.dependencies import get_current_user
from app.modules.expenses.models import Expense
from app.modules.expenses.repository import (
    category_totals,
    get_allocations,
    get_expense,
    list_expenses,
)
from app.modules.expenses.schemas import (
    AllocationOut,
    CategoryTotalOut,
    ExpenseCreateIn,
    ExpenseOut,
    ExpenseUpdateIn,
    PayIn,
)
from app.modules.expenses.service import (
    cancel_expense,
    create_expense,
    pay_expense,
    reverse_expense,
)
from app.modules.users.models import User

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/expenses", tags=["expenses"])


def _out(db: Session, e: Expense) -> ExpenseOut:
    allocs = [
        AllocationOut(member_id=str(a.member_id), amount=a.amount)
        for a in get_allocations(db, e.id)
    ]
    return ExpenseOut(
        id=str(e.id), category_id=str(e.category_id), amount=e.amount, expense_date=e.expense_date,
        paid_by_member_id=str(e.paid_by_member_id) if e.paid_by_member_id else None,
        beneficiary_member_id=str(e.beneficiary_member_id) if e.beneficiary_member_id else None,
        account_id=str(e.account_id) if e.account_id else None,
        merchant=e.merchant, description=e.description, is_shared=e.is_shared,
        status=e.status, notes=e.notes, allocations=allocs,
    )


@router.get("", response_model=list[ExpenseOut])
def list_(workspace_id: uuid.UUID, status: str | None = None,
          user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    return [_out(db, e) for e in list_expenses(db, workspace_id, status)]


@router.get("/category-totals", response_model=list[CategoryTotalOut])
def totals(workspace_id: uuid.UUID, month: str,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    return [CategoryTotalOut(category_id=str(cid), total=total)
            for cid, total in category_totals(db, workspace_id, month)]


@router.post("", response_model=ExpenseOut, status_code=201)
def create(workspace_id: uuid.UUID, body: ExpenseCreateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    e = create_expense(db, workspace_id, body.model_dump(), user.id)
    return _out(db, e)


@router.get("/{expense_id}", response_model=ExpenseOut)
def detail(workspace_id: uuid.UUID, expense_id: uuid.UUID,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db)
    e = get_expense(db, workspace_id, expense_id)
    if e is None:
        raise api_error(404, "not_found", "Expense not found")
    return _out(db, e)


@router.patch("/{expense_id}", response_model=ExpenseOut)
def update(workspace_id: uuid.UUID, expense_id: uuid.UUID, body: ExpenseUpdateIn,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    e = get_expense(db, workspace_id, expense_id)
    if e is None:
        raise api_error(404, "not_found", "Expense not found")
    if e.status != "planned":
        raise api_error(409, "locked", "Only planned expenses can be edited")
    data = body.model_dump(exclude_unset=True)
    if "category_id" in data and data["category_id"]:
        e.category_id = uuid.UUID(data.pop("category_id"))
    for f, v in data.items():
        setattr(e, f, v)
    db.commit()
    db.refresh(e)
    return _out(db, e)


@router.post("/{expense_id}/pay", response_model=ExpenseOut)
def pay(workspace_id: uuid.UUID, expense_id: uuid.UUID, body: PayIn,
        user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    e = get_expense(db, workspace_id, expense_id)
    if e is None:
        raise api_error(404, "not_found", "Expense not found")
    account = get_account(db, workspace_id, uuid.UUID(body.account_id))
    if account is None:
        raise api_error(400, "invalid_account", "Account not found in this workspace")
    return _out(db, pay_expense(db, e, account, user.id))


@router.post("/{expense_id}/cancel", response_model=ExpenseOut)
def cancel(workspace_id: uuid.UUID, expense_id: uuid.UUID,
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="member")
    e = get_expense(db, workspace_id, expense_id)
    if e is None:
        raise api_error(404, "not_found", "Expense not found")
    return _out(db, cancel_expense(db, e, user.id))


@router.post("/{expense_id}/reverse", response_model=ExpenseOut)
def reverse(workspace_id: uuid.UUID, expense_id: uuid.UUID,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    require_workspace_access(workspace_id, user, db, min_role="admin")
    e = get_expense(db, workspace_id, expense_id)
    if e is None:
        raise api_error(404, "not_found", "Expense not found")
    return _out(db, reverse_expense(db, e, user.id))
