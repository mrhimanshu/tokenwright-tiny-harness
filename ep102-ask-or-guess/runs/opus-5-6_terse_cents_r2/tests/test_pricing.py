import pytest
from shopkit.checkout import place_order
from shopkit.models import Product
from shopkit.money import Money
from shopkit.receipt import render_receipt


@pytest.mark.parametrize("cart, region, tax", [
    # per-line rounding would give 2.21 + 0.35 = 2.56
    ({"MUG-TI": 1, "LAMP-H": 1}, "NY", "2.57"),
    # exactly 2.5 cents: half-up gives 3, banker's rounding gives 2
    ({"STICKER": 1}, "TX", "0.03"),
    ({"MUG-TI": 2, "SOCK-W": 3}, "OR", "0.00"),
])
def test_charged_total_matches_receipt(store, cart, region, tax):
    store.add_product(Product("STICKER", "Sticker", Money.from_str("0.40"), stock=5))
    o = place_order(store, "c1", cart, region)
    assert o.tax == Money.from_str(tax)
    assert render_receipt(o).splitlines()[-1] == f"Total  {o.total}"
