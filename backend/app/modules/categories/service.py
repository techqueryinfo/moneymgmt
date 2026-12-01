import uuid

from sqlalchemy.orm import Session

from app.modules.categories.models import ExpenseCategory

DEFAULT_CATEGORIES = [
    "Grocery",
    "Food and dining",
    "Rent",
    "Electricity",
    "Water",
    "Gas",
    "Mobile and internet",
    "Fuel",
    "Transport",
    "Medical",
    "Education",
    "School fees",
    "Shopping",
    "Entertainment",
    "Travel",
    "Household maintenance",
    "Personal care",
    "Donations",
    "Other",
]


def seed_default_categories(db: Session, workspace_id: uuid.UUID) -> None:
    for name in DEFAULT_CATEGORIES:
        db.add(ExpenseCategory(workspace_id=workspace_id, name=name, is_default=True))
    db.flush()
