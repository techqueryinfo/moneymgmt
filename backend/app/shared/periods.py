from datetime import date


def period_bounds(period_type: str, anchor: date) -> tuple[date, date]:
    """Return (start, end_exclusive) for the period containing anchor."""
    if period_type == "month":
        start = date(anchor.year, anchor.month, 1)
        if anchor.month == 12:
            end = date(anchor.year + 1, 1, 1)
        else:
            end = date(anchor.year, anchor.month + 1, 1)
    elif period_type == "quarter":
        q_index = (anchor.month - 1) // 3
        start_month = q_index * 3 + 1
        start = date(anchor.year, start_month, 1)
        end_month = start_month + 3
        if end_month > 12:
            end = date(anchor.year + 1, end_month - 12, 1)
        else:
            end = date(anchor.year, end_month, 1)
    elif period_type == "year":
        start = date(anchor.year, 1, 1)
        end = date(anchor.year + 1, 1, 1)
    else:
        raise ValueError(f"Unknown period_type: {period_type}")
    return start, end
