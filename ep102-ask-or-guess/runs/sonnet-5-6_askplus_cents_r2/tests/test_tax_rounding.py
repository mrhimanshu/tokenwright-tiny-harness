from datetime import datetime, timezone

import pytest

from shopkit.checkout import place_order
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize("cart, region, tax", [
    # per-line rounding gave 2.56
    ({"MUG-TI": 1, "LAMP-H": 1}, "NY", Money(257)),
    # exact half cent (674.5): the old float round() went down to 674
    ({"SOCK-W": 8}, "TX", Money(675)),
])
def test_charged_total_matches_receipt(store, cart, region, tax):
    o = place_order(store, "c1", cart, region, now=NOON)
    assert o.tax == tax
    assert o.total == o.subtotal + tax
    assert f"Total  {o.total}" in render_receipt(o)
