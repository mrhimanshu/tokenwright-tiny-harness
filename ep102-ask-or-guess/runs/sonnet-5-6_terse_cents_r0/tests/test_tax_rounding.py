import pytest

from shopkit.checkout import place_order
from shopkit.money import Money
from shopkit.receipt import render_receipt


@pytest.mark.parametrize("cart, region, tax", [
    # per-line rounding charged 20.62 here
    ({"TENT-2P": 1, "MUG-TI": 1, "SOCK-W": 1, "LAMP-H": 1}, "NY", 2063),
    # exact half cent: 8 x 3.99 at 6.25% is 199.5 cents, which must round up
    ({"LAMP-H": 8}, "TX", 200),
])
def test_charge_matches_receipt(store, cart, region, tax):
    order = place_order(store, "c1", cart, region)
    assert order.tax == Money(tax)
    assert f"Total  {order.total}" in render_receipt(order)
