"""VAT: one rate set by the admin, added on top of every entered (VAT-exclusive) price."""
from decimal import Decimal

from sqlalchemy import select

from app.services.billing import money


async def get_vat_rate(db) -> Decimal:
    """VAT percentage from the 'vat_rate' setting; 0 when unset or invalid."""
    from app.models.settings import SystemSetting
    value = (await db.execute(select(SystemSetting.value).where(SystemSetting.key == "vat_rate"))).scalar_one_or_none()
    try:
        rate = Decimal(str(value or 0))
    except Exception:
        return Decimal("0")
    return rate if Decimal("0") <= rate <= Decimal("100") else Decimal("0")


def vat_on(net, rate) -> Decimal:
    """VAT on a VAT-exclusive amount, rounded half-up to the pesewa."""
    return money(money(net) * Decimal(str(rate or 0)) / 100)


def tax_lines(tax, rate) -> list[tuple[str, Decimal]]:
    """Receipt lines for the tax on a bill. The 20% standard rate is VAT 15% + NHIL 2.5% + GETFund 2.5%;
    bills made at any other rate keep their single VAT line."""
    tax = money(tax)
    if tax <= 0:
        return []
    if not rate or Decimal(str(rate)) != 20:
        return [(f"VAT ({float(rate):g}%)" if rate else "VAT", tax)]
    levy = money(tax / 8)  # 2.5 of the 20
    # VAT takes the rounding pesewa so the lines always add up to the tax charged
    return [("VAT (15%)", tax - 2 * levy), ("NHIL (2.5%)", levy), ("GETFUND (2.5%)", levy)]


def vat_share(paid, vat, gross) -> Decimal:
    """How much of a (part) payment is VAT, in proportion to the bill."""
    gross = money(gross)
    if gross <= 0:
        return Decimal("0.00")
    return money(money(paid) * money(vat) / gross)
