import pytest

from shopkit.checkout import place_order
from shopkit.money import Money
from shopkit.receipt import render_receipt


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_charged_total_matches_receipt(store, region):
    cart = {"TENT-2P": 1, "MUG-TI": 1, "SOCK-W": 1, "LAMP-H": 1}
    order = place_order(store, "c1", cart, region)
    receipt = render_receipt(order)
    assert f"  {order.tax}\n" in receipt
    assert receipt.endswith(f"Total  {order.total}")


def test_tax_is_rounded_once_on_the_subtotal(store):
    # NY 8.875% on 3.99 + 24.95 = 28.94 is 256.84c -> 257c.
    # Rounding each line instead gives 35c + 221c = 256c.
    order = place_order(store, "c1", {"LAMP-H": 1, "MUG-TI": 1}, "NY")
    assert order.tax == Money(257)
