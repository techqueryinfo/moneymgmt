"""CSV bulk import: income, expenses, MF transactions."""
import csv
import io
import uuid
from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from app.modules.expenses.models import Expense
from app.modules.income.models import IncomeTransaction
from app.modules.mutual_funds.models import MFTransaction

_INCOME_TYPES = {"salary", "bonus", "business", "freelance", "rental", "interest", "other"}
_EXPENSE_STATUSES = {"planned", "paid"}
_INCOME_STATUSES = {"expected", "received"}
_MF_TX_TYPES = {"purchase", "redemption", "switch_in", "switch_out", "dividend", "sip_purchase"}


def _parse_date(val: str, row_num: int, field: str) -> date:
    from datetime import datetime
    val = val.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(val, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Row {row_num}: {field} '{val}' is not a valid date (use YYYY-MM-DD)")


def _parse_decimal(val: str, row_num: int, field: str) -> Decimal:
    try:
        return Decimal(val.strip().replace(",", ""))
    except InvalidOperation:
        raise ValueError(f"Row {row_num}: {field} '{val}' is not a valid number")


def import_income(
    db: Session,
    workspace_id: uuid.UUID,
    csv_text: str,
    dry_run: bool = False,
) -> dict:
    """
    Expected columns: name, income_type, amount, status, received_date (or expected_date)
    Optional: notes
    """
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    errors = []
    rows_ok = []

    required = {"name", "income_type", "amount"}
    if not reader.fieldnames or not required.issubset({f.strip().lower() for f in reader.fieldnames}):
        return {"imported": 0, "errors": ["CSV must have columns: name, income_type, amount"], "preview": []}

    for i, row in enumerate(reader, start=2):
        row = {k.strip().lower(): v.strip() for k, v in row.items()}
        try:
            name = row.get("name", "").strip()
            if not name:
                raise ValueError(f"Row {i}: name is required")
            income_type = row.get("income_type", "other").lower()
            if income_type not in _INCOME_TYPES:
                raise ValueError(f"Row {i}: income_type '{income_type}' invalid. Use: {', '.join(_INCOME_TYPES)}")
            amount = _parse_decimal(row.get("amount", ""), i, "amount")
            if amount <= 0:
                raise ValueError(f"Row {i}: amount must be positive")
            status = row.get("status", "expected").lower()
            if status not in _INCOME_STATUSES:
                raise ValueError(f"Row {i}: status must be 'expected' or 'received'")
            received_date = None
            expected_date = None
            if row.get("received_date"):
                received_date = _parse_date(row["received_date"], i, "received_date")
            if row.get("expected_date"):
                expected_date = _parse_date(row["expected_date"], i, "expected_date")
            notes = row.get("notes", None) or None
            rows_ok.append(dict(name=name, income_type=income_type, amount=amount, status=status,
                                received_date=received_date, expected_date=expected_date, notes=notes))
        except ValueError as e:
            errors.append(str(e))

    if errors or dry_run:
        return {"imported": 0, "errors": errors, "preview": rows_ok[:5]}

    for r in rows_ok:
        db.add(IncomeTransaction(
            workspace_id=workspace_id,
            name=r["name"],
            income_type=r["income_type"],
            amount=r["amount"],
            currency="INR",
            status=r["status"],
            received_date=r["received_date"],
            expected_date=r["expected_date"],
            notes=r["notes"],
        ))
    db.commit()
    return {"imported": len(rows_ok), "errors": []}


def import_expenses(
    db: Session,
    workspace_id: uuid.UUID,
    csv_text: str,
    dry_run: bool = False,
) -> dict:
    """
    Expected columns: category_id, amount, expense_date, status
    Optional: description, notes
    """
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    errors = []
    rows_ok = []

    required = {"category_id", "amount", "expense_date"}
    if not reader.fieldnames or not required.issubset({f.strip().lower() for f in reader.fieldnames}):
        return {"imported": 0, "errors": ["CSV must have columns: category_id, amount, expense_date"], "preview": []}

    for i, row in enumerate(reader, start=2):
        row = {k.strip().lower(): v.strip() for k, v in row.items()}
        try:
            cat_id_str = row.get("category_id", "").strip()
            try:
                cat_id = uuid.UUID(cat_id_str)
            except Exception:
                raise ValueError(f"Row {i}: category_id '{cat_id_str}' is not a valid UUID")
            amount = _parse_decimal(row.get("amount", ""), i, "amount")
            if amount <= 0:
                raise ValueError(f"Row {i}: amount must be positive")
            expense_date = _parse_date(row.get("expense_date", ""), i, "expense_date")
            status = row.get("status", "paid").lower()
            if status not in _EXPENSE_STATUSES:
                raise ValueError(f"Row {i}: status must be 'planned' or 'paid'")
            description = row.get("description", None) or None
            notes = row.get("notes", None) or None
            rows_ok.append(dict(category_id=cat_id, amount=amount, expense_date=expense_date,
                                status=status, description=description, notes=notes))
        except ValueError as e:
            errors.append(str(e))

    if errors or dry_run:
        return {"imported": 0, "errors": errors, "preview": rows_ok[:5]}

    for r in rows_ok:
        db.add(Expense(
            workspace_id=workspace_id,
            category_id=r["category_id"],
            amount=r["amount"],
            expense_date=r["expense_date"],
            status=r["status"],
            description=r["description"],
            notes=r["notes"],
        ))
    db.commit()
    return {"imported": len(rows_ok), "errors": []}


def import_mf_transactions(
    db: Session,
    workspace_id: uuid.UUID,
    folio_id: uuid.UUID,
    csv_text: str,
    dry_run: bool = False,
) -> dict:
    """
    Expected columns: transaction_type, amount, units, nav, transaction_date
    Optional: reference_number, notes
    """
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    errors = []
    rows_ok = []

    required = {"transaction_type", "amount", "units", "nav", "transaction_date"}
    if not reader.fieldnames or not required.issubset({f.strip().lower() for f in reader.fieldnames}):
        return {"imported": 0, "errors": [
            "CSV must have columns: transaction_type, amount, units, nav, transaction_date"
        ], "preview": []}

    for i, row in enumerate(reader, start=2):
        row = {k.strip().lower(): v.strip() for k, v in row.items()}
        try:
            tx_type = row.get("transaction_type", "").lower()
            if tx_type not in _MF_TX_TYPES:
                raise ValueError(f"Row {i}: transaction_type '{tx_type}' invalid. Use: {', '.join(_MF_TX_TYPES)}")
            amount = _parse_decimal(row.get("amount", ""), i, "amount")
            units = _parse_decimal(row.get("units", ""), i, "units")
            nav = _parse_decimal(row.get("nav", ""), i, "nav")
            tx_date = _parse_date(row.get("transaction_date", ""), i, "transaction_date")
            notes = row.get("notes", None) or None
            rows_ok.append(dict(transaction_type=tx_type, amount=amount, units=units,
                                nav=nav, transaction_date=tx_date, notes=notes))
        except ValueError as e:
            errors.append(str(e))

    if errors or dry_run:
        return {"imported": 0, "errors": errors, "preview": rows_ok[:5]}

    for r in rows_ok:
        db.add(MFTransaction(
            folio_id=folio_id,
            workspace_id=workspace_id,
            transaction_type=r["transaction_type"],
            amount=r["amount"],
            units=r["units"],
            nav=r["nav"],
            transaction_date=r["transaction_date"],
            notes=r["notes"],
            status="recorded",
        ))
    db.commit()
    return {"imported": len(rows_ok), "errors": []}
