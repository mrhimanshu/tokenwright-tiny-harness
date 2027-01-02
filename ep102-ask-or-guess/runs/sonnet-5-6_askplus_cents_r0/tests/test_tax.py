from shopkit.checkout import place_order
from shopkit.money import Money
from shopkit.receipt import render_receipt


def test_tax_is_rounded_once_on_subtotal(store):
    # Per line: 2.21 + 0.35 = 2.56. On the 28.94 subtotal: 2.568425 -> 2.57.
    o = place_order(store, "c1", {"MUG-TI": 1, "LAMP-H": 1}, "NY")
    assert o.tax == Money(257)
    assert o.total == Money(3151)
    assert "Total  $31.51" in render_receipt(o)


def test_receipt_shows_what_was_charged(store):
    o = place_order(store, "c1", {"MUG-TI": 1, "LAMP-H": 1}, "NY")
    o.tax, o.total = Money(256), Money(3150)  # an order stored with the old rounding
    receipt = render_receipt(o)
    assert "$2.56" in receipt
    assert "Total  $31.50" in receipt
