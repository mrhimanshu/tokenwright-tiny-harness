from shopkit.checkout import place_order
from shopkit.models import LineItem
from shopkit.money import Money
from shopkit.pricing import compute_totals
from shopkit.receipt import render_receipt


def test_tax_is_rounded_once_on_subtotal_and_matches_receipt(store):
    # Per-line rounding would give 2.21 + 0.35 = 2.56; 28.94 * 8.875% = 2.568...
    o = place_order(store, "c1", {"MUG-TI": 1, "LAMP-H": 1}, "NY")
    assert o.tax == Money(257)
    assert o.total == Money(3151)
    lines = render_receipt(o).splitlines()
    assert lines[-2].endswith(f"  {o.tax}")
    assert lines[-1] == f"Total  {o.total}"


def test_half_cent_of_tax_rounds_up():
    # 10.00 * 6.25% = 62.5 cents; round() would go to the even 62.
    items = [LineItem("X", 1, Money(1000))]
    assert compute_totals(items, "TX") == (Money(1000), Money(63), Money(1063))
