import pytest

from shopkit import config
from shopkit.checkout import place_order
from shopkit.receipt import render_receipt


@pytest.mark.parametrize("region", sorted(config.TAX_RATES))
@pytest.mark.parametrize("cart", [
    {"MUG-TI": 1},
    {"MUG-TI": 1, "SOCK-W": 1, "LAMP-H": 1},
    {"TENT-2P": 2, "MUG-TI": 3, "SOCK-W": 7, "LAMP-H": 5},
])
def test_charged_total_matches_receipt(store, region, cart):
    order = place_order(store, "c1", cart, region)
    lines = render_receipt(order).splitlines()
    assert lines[-1] == f"Total  {order.total}"
    assert lines[-2].endswith(f"  {order.tax}")
