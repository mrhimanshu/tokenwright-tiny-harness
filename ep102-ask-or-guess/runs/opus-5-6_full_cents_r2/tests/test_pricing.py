from datetime import datetime, timezone

import pytest

from shopkit.checkout import place_order
from shopkit.models import LineItem
from shopkit.money import Money
from shopkit.pricing import compute_totals
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_tax_is_rounded_once_on_the_subtotal(store):
    # Per line: 221.43 -> 221 and 35.41 -> 35 (256). On the subtotal: 256.84 -> 257.
    o = place_order(store, "c1", {"MUG-TI": 1, "LAMP-H": 1}, "NY", now=NOON)
    assert (o.subtotal, o.tax, o.total) == (Money(2894), Money(257), Money(3151))


def test_tax_rounds_half_up():
    # 40c * 6.25% is exactly 2.5c; round() would give 2.
    assert compute_totals([LineItem("X", 1, Money(40))], "TX") == (Money(40), Money(3), Money(43))


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
@pytest.mark.parametrize("cart", [
    {"MUG-TI": 1, "LAMP-H": 1},
    {"TENT-2P": 1, "SOCK-W": 3, "LAMP-H": 2},
    {"TENT-2P": 2, "MUG-TI": 5, "SOCK-W": 1, "LAMP-H": 1},
])
def test_charged_amounts_match_receipt(store, region, cart):
    o = place_order(store, "c1", cart, region, now=NOON)
    lines = render_receipt(o).splitlines()
    assert lines[-3] == f"Subtotal  {o.subtotal}"
    assert lines[-2].endswith(f"  {o.tax}")
    assert lines[-1] == f"Total  {o.total}"
