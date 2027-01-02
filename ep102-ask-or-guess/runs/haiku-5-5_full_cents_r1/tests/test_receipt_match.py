from datetime import datetime, timezone

from shopkit.checkout import place_order
from shopkit.money import Money
from shopkit.models import LineItem
from shopkit.pricing import compute_totals
from shopkit.receipt import render_receipt
from shopkit.models import Order

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_tax_is_on_subtotal_not_per_line():
    # 3 lines of $0.05 at 8.875% NY: per-line rounding gives 0 each (0.0044 -> 0), subtotal 0.15 -> 0.01
    items = [LineItem("A", 1, Money(5)), LineItem("B", 1, Money(5)), LineItem("C", 1, Money(5))]
    sub, tax, tot = compute_totals(items, "NY")
    assert sub == Money(15)
    assert tax == Money(1)
    assert tot == Money(16)


def test_totals_match_receipt(store):
    o = place_order(store, "c1", {"MUG-TI": 3, "SOCK-W": 1}, "NY", now=NOON)
    text = render_receipt(o)
    assert f"Subtotal  {o.subtotal}" in text
    tax_line = next(l for l in text.splitlines() if l.startswith("Tax ("))
    assert tax_line.endswith(f"  {o.tax}")
    assert f"Total  {o.total}" in text
    assert o.total == o.subtotal + o.tax
