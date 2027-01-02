"""Shop-wide settings. Other modules read these at call time (tests monkeypatch them)."""
from decimal import Decimal

SHOP_NAME = "Acme Outdoor"
SHOP_TZ = "America/New_York"  # the shop's business day runs on this clock

# Sales tax by shipping region.
TAX_RATES = {
    "NY": Decimal("0.08875"),
    "CA": Decimal("0.0725"),
    "TX": Decimal("0.0625"),
    "OR": Decimal("0"),
}

# Promo codes that only work on a customer's first order.
FIRST_ORDER_CODES = {"WELCOME15"}

# Promo codes set up by marketing. Each is valid through its "expires" date (SHOP_TZ).
DISCOUNTS = {
    "SAVE10": {"kind": "percent", "value": "10", "expires": "2027-03-31"},
    "WELCOME15": {"kind": "percent", "value": "15", "expires": "2027-06-30"},
    "TENOFF": {"kind": "fixed", "value": "10.00", "expires": "2027-12-31"},
    "FIVEOFF": {"kind": "fixed", "value": "5.00", "expires": "2026-12-31"},
}
