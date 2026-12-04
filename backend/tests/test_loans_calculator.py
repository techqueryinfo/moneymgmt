from decimal import Decimal
import pytest
from app.modules.loans.calculator import emi_amount, amortize_segment


def test_emi_standard():
    # 1 lakh at 8.5% for 12 months
    result = emi_amount(Decimal("100000"), Decimal("8.5"), 12)
    # Known value ~8718.46
    assert 8700 < float(result) < 8750


def test_emi_zero_rate():
    result = emi_amount(Decimal("120000"), Decimal("0"), 12)
    assert result == Decimal("10000.00")


def test_emi_positive():
    result = emi_amount(Decimal("500000"), Decimal("10"), 60)
    assert result > 0


def test_amortize_segment_row_count():
    rows = amortize_segment(Decimal("100000"), Decimal("8.5"), Decimal("8718.46"), 12)
    assert len(rows) == 12


def test_amortize_segment_final_closing_near_zero():
    emi = emi_amount(Decimal("100000"), Decimal("8.5"), 12)
    rows = amortize_segment(Decimal("100000"), Decimal("8.5"), emi, 12)
    final_closing = abs(float(rows[-1]["closing_balance"]))
    assert final_closing < 1.0  # within ₹1


def test_amortize_segment_principal_plus_interest_approx_emi():
    emi = emi_amount(Decimal("100000"), Decimal("10"), 24)
    rows = amortize_segment(Decimal("100000"), Decimal("10"), emi, 24)
    for row in rows[:-1]:  # skip last (absorbs rounding)
        diff = abs(float(row["principal"] + row["interest"] - row["emi"]))
        assert diff < 1.0


def test_amortize_segment_months_in_row():
    rows = amortize_segment(Decimal("50000"), Decimal("12"), Decimal("2500"), 20)
    for i, row in enumerate(rows):
        assert row["month"] == i + 1
