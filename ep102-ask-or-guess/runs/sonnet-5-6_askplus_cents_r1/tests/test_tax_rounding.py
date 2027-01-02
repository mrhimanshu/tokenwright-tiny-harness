from datetime import datetime, timezone

import pytest

from shopkit.checkout import place_order
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
@pytest.mark.parametrize("cart", [
    {"MUG-TI": 1, "SOCK-W": 1},
    {"TENT-2P": 1, "MUG-TI": 3, "SOCK-W": 7, "LAMP-H": 1},
    {"MUG-TI": 2},  # TX: exactly half a cent of tax to round
])
def test_charged_amounts_match_receipt(store, region, cart):
    order = place_order(store, "c1", cart, region, now=NOON)
    receipt = render_receipt(order)
    assert f"  {order.tax}\n" in receipt
    assert receipt.endswith(f"Total  {order.total}")
