from decimal import Decimal, ROUND_HALF_UP


def emi_amount(principal: Decimal, annual_rate: Decimal, tenure_months: int) -> Decimal:
    p = Decimal(str(principal))
    r = Decimal(str(annual_rate)) / 12 / 100
    n = tenure_months
    if r == 0:
        return (p / n).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    factor = (1 + r) ** n
    emi = p * r * factor / (factor - 1)
    return emi.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def amortize_segment(
    opening_balance: Decimal,
    annual_rate: Decimal,
    emi: Decimal,
    months: int,
) -> list[dict]:
    rows = []
    balance = Decimal(str(opening_balance))
    r = Decimal(str(annual_rate)) / 12 / 100
    emi = Decimal(str(emi))

    for month in range(1, months + 1):
        interest = (balance * r).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        principal = emi - interest
        if month == months:
            # absorb rounding — close to 0
            principal = balance
        closing = balance - principal
        rows.append({
            "month": month,
            "opening_balance": balance,
            "emi": emi,
            "principal": principal,
            "interest": interest,
            "closing_balance": closing,
        })
        balance = closing
        if balance <= 0:
            break

    return rows
