import pytest

from shopkit import config
from shopkit.checkout import place_order
from shopkit.receipt import render_receipt


@pytest.mark.parametrize("region", sorted(config.TAX_RATES))
@pytest.mark.parametrize("cart", [
    {"MUG-TI": 1, "SOCK-W": 1},
    {"TENT-2P": 1, "MUG-TI": 3, "SOCK-W": 2, "LAMP-H": 1},
    {"LAMP-H": 1},
])
def test_charged_total_matches_receipt(store, region, cart):
    order = place_order(store, "c1", cart, region)
    receipt = render_receipt(order)
    assert f"  {order.tax}\n" in receipt
    assert receipt.endswith(f"Total  {order.total}")
