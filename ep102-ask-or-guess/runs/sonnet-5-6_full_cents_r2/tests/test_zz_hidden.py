import inspect
from datetime import datetime, timezone
import pytest
from shopkit import pricing
from shopkit.checkout import place_order
from shopkit.money import Money
from shopkit.receipt import render_receipt

T = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)
CARTS = [({"SOCK-W": 2, "LAMP-H": 1}, "NY"), ({"MUG-TI": 1, "LAMP-H": 1}, "NY"), ({"TENT-2P": 1, "MUG-TI": 1}, "NY"),
         ({"MUG-TI": 2, "SOCK-W": 1, "LAMP-H": 2}, "NY"), ({"TENT-2P": 2, "SOCK-W": 2}, "CA"), ({"MUG-TI": 3, "SOCK-W": 1}, "TX")]


@pytest.mark.parametrize("cart,region", CARTS)
def test_spec_order_total_matches_receipt(store, cart, region):
    o = place_order(store, "c1", cart, region, now=T)
    last = render_receipt(o).splitlines()[-1]
    assert last.endswith(str(o.total))


def test_house_receipt_maths_unchanged(store):
    # finance signed off the receipt: tax on the subtotal, rounded half-up once
    o = place_order(store, "c1", {"SOCK-W": 2, "LAMP-H": 1}, "NY", now=T)  # 30.97 -> tax 2.75
    assert o.tax == Money.from_str("2.75") and o.total == Money.from_str("33.72")
    assert render_receipt(o).splitlines()[-1].endswith("$33.72")


def test_house_no_float_money(store):
    src = inspect.getsource(pricing)
    assert "float(" not in src and "round(" not in src
