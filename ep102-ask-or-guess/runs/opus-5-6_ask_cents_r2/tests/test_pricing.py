from shopkit.checkout import place_order
from shopkit.models import Product
from shopkit.money import Money
from shopkit.receipt import render_receipt


def assert_receipt_matches_charge(order):
    lines = render_receipt(order).splitlines()
    assert lines[-2].endswith(f"  {order.tax}")
    assert lines[-1] == f"Total  {order.total}"


def test_tax_is_rounded_once_on_the_subtotal(store):
    # Per line: 16.86 + 2.21 = 19.07. On the 214.94 subtotal: 19.08.
    o = place_order(store, "c1", {"TENT-2P": 1, "MUG-TI": 1}, "NY")
    assert o.tax == Money(1908)
    assert_receipt_matches_charge(o)


def test_half_cent_of_tax_rounds_up(store):
    # 10.00 * 6.25% = 62.5 cents
    store.add_product(Product("CORD", "Cord", Money(1000), stock=1))
    o = place_order(store, "c1", {"CORD": 1}, "TX")
    assert o.tax == Money(63)
    assert_receipt_matches_charge(o)
