import csv, os
from harbor.billing.rules import EXPRESS_MULTIPLIER, small_order_fee

_HERE = os.path.dirname(os.path.abspath(__file__))


def _surcharge(code):
    with open(os.path.join(_HERE, "regions.csv")) as f:
        for row in csv.DictReader(f):
            if row["code"] == code:
                return int(row["surcharge_cents"])
    return 0


def shipping_fee(order_cents, region, express=False):
    base = 499 + _surcharge(region) + small_order_fee(order_cents)
    if express:
        base = int(base * EXPRESS_MULTIPLIER)
    return base
