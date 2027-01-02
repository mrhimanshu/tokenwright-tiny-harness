"""The amount charged must match the receipt, to the cent."""
import pytest
from shopkit.checkout import place_order
from shopkit.money import Money
from shopkit.receipt import render_receipt


@pytest.mark.parametrize("cart, region, tax_cents", [
    # per line: 35.41 -> 35 plus 221.43 -> 221 = 256; on the subtotal: 256.84 -> 257
    ({"LAMP-H": 1, "MUG-TI": 1}, "NY", 257),
    # exact half cent: 10792 * 0.0625 = 674.5 -> 675 (round-half-even gave 674)
    ({"SOCK-W": 8}, "TX", 675),
    # no tax
    ({"MUG-TI": 2}, "OR", 0),
])
def test_charge_matches_receipt(store, cart, region, tax_cents):
    o = place_order(store, "c1", cart, region)
    assert o.tax == Money(tax_cents)
    assert o.total == o.subtotal + o.tax
    assert render_receipt(o).splitlines()[-1] == f"Total  {o.total}"
