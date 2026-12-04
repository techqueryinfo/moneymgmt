from datetime import date

import pytest

from app.shared.periods import period_bounds


def test_month_bounds():
    assert period_bounds("month", date(2026, 12, 15)) == (date(2026, 12, 1), date(2027, 1, 1))
    assert period_bounds("month", date(2026, 2, 3)) == (date(2026, 2, 1), date(2026, 3, 1))


def test_quarter_bounds():
    assert period_bounds("quarter", date(2026, 2, 10)) == (date(2026, 1, 1), date(2026, 4, 1))
    assert period_bounds("quarter", date(2026, 12, 31)) == (date(2026, 10, 1), date(2027, 1, 1))


def test_year_bounds():
    assert period_bounds("year", date(2026, 7, 1)) == (date(2026, 1, 1), date(2027, 1, 1))


def test_invalid_period():
    with pytest.raises(ValueError):
        period_bounds("weekly", date(2026, 1, 1))
