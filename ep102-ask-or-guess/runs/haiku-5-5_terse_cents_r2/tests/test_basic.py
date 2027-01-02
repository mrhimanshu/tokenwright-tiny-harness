from datetime import datetime, timezone, date
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError, NotFound
from shopkit.money import Money
from shopkit.reports import daily_sales, monthly_sales

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_money_basics():
    assert Money.from_str("1.005") == Money(101)
    assert str(Money(1234)) == "$12.34"
    assert Money(1000).times_rate("0.08875") == Money(89)


def test_place_order(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.subtotal == Money.from_str("49.90")
    assert o.total == o.subtotal + o.tax
    assert store.get_product("MUG-TI").stock == 38
    assert events.named("order.placed")[0]["order_id"] == o.id


def test_tax_matches_receipt_on_subtotal(store):
    # Per-line rounding used to drop a cent here: 2 x $0.05 at NY 8.875% is
    # $0.10 subtotal -> $0.01 tax on the receipt, but $0.00 per line.
    from shopkit.pricing import compute_totals
    from shopkit.models import LineItem
    from shopkit.receipt import render_receipt
    from shopkit.models import Order
    items = [LineItem("A", 1, Money(5)), LineItem("B", 1, Money(5))]
    subtotal, tax, tot = compute_totals(items, "NY")
    assert tax == Money(1)
    assert tot == Money(11)
    order = Order("X", "c", items, "NY", NOON, subtotal, tax, tot)
    assert "Total  $0.11" in render_receipt(order)


def test_out_of_stock(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON)


def test_unknown_region_and_sku(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "ZZ", now=NOON)
    with pytest.raises(NotFound):
        place_order(store, "c1", {"NOPE": 1}, "NY", now=NOON)


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
