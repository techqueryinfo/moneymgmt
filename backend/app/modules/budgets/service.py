import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import api_error
from app.modules.budgets.models import Budget, BudgetCategory
from app.modules.budgets.repository import get_lines
from app.modules.expenses.repository import paid_total, paid_totals_by_category
from app.shared.periods import period_bounds


def _status(percent: float, thresholds: list[int]) -> str:
    near = max([t for t in thresholds if t < 100], default=90)
    if percent >= 100:
        return "over"
    if percent >= near:
        return "near"
    return "within"


def _line(limit, actual: Decimal, thresholds: list[int], category_id=None) -> dict:
    actual = Decimal(actual).quantize(Decimal("0.01"))
    if limit is None:
        return {"category_id": category_id, "limit": None, "actual": actual,
                "remaining": None, "percent_used": 0.0, "status": "within"}
    pct = float(round((actual / limit * 100), 1)) if limit and limit > 0 else 0.0
    return {"category_id": category_id, "limit": limit, "actual": actual,
            "remaining": limit - actual, "percent_used": pct,
            "status": _status(pct, thresholds)}


def compute_budget(db: Session, budget: Budget) -> dict:
    start, end = period_bounds(budget.period_type, budget.period_start)
    thresholds = budget.alert_thresholds or [70, 90, 100]

    totals = {str(cid): amount for cid, amount in paid_totals_by_category(db, budget.workspace_id, start, end)}
    overall_actual = paid_total(db, budget.workspace_id, start, end)

    categories = []
    for line in get_lines(db, budget.id):
        actual = Decimal(str(totals.get(str(line.category_id), 0)))
        categories.append(_line(line.limit_amount, actual, thresholds, str(line.category_id)))

    overall = _line(budget.overall_limit, Decimal(str(overall_actual)), thresholds, None)
    return {"overall": overall, "categories": categories}


def _replace_lines(db: Session, budget: Budget, categories: list[dict]):
    db.query(BudgetCategory).filter_by(budget_id=budget.id).delete()
    seen = set()
    for c in categories:
        cid = c["category_id"]
        if cid in seen:
            raise api_error(400, "duplicate_category", "Each category can appear once per budget")
        seen.add(cid)
        db.add(BudgetCategory(
            workspace_id=budget.workspace_id, budget_id=budget.id,
            category_id=uuid.UUID(cid), limit_amount=Decimal(str(c["limit_amount"])),
        ))
    db.flush()


def create_budget(db: Session, workspace_id: uuid.UUID, data: dict) -> Budget:
    existing = db.query(Budget).filter_by(
        workspace_id=workspace_id, period_type=data["period_type"], period_start=data["period_start"]
    ).first()
    if existing is not None:
        raise api_error(409, "budget_exists", "A budget for this period already exists")
    budget = Budget(
        workspace_id=workspace_id,
        name=data["name"],
        period_type=data["period_type"],
        period_start=data["period_start"],
        overall_limit=data.get("overall_limit"),
        carry_forward=bool(data.get("carry_forward")),
        alert_thresholds=data.get("alert_thresholds") or [70, 90, 100],
    )
    db.add(budget)
    db.flush()
    _replace_lines(db, budget, data.get("categories") or [])
    db.commit()
    db.refresh(budget)
    return budget


def update_budget(db: Session, budget: Budget, data: dict) -> Budget:
    for field in ("name", "overall_limit", "carry_forward", "alert_thresholds"):
        if field in data and data[field] is not None:
            setattr(budget, field, data[field])
    if data.get("categories") is not None:
        _replace_lines(db, budget, data["categories"])
    db.commit()
    db.refresh(budget)
    return budget
