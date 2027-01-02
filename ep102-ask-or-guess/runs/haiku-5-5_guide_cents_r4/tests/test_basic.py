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


def test_tax_matches_receipt_rounding():
    from shopkit.models import LineItem, Order
    from shopkit.pricing import compute_totals
    from shopkit.receipt import render_receipt

    # Two $0.50 lines in NY: per-line rounding would give 4c + 4c = 8c,
    # but the receipt taxes the $1.00 subtotal once: 8.875c -> 9c.
    items = [LineItem("A", 1, Money(50)), LineItem("B", 1, Money(50))]
    subtotal, tax, tot = compute_totals(items, "NY")
    assert subtotal == Money(100)
    assert tax == Money(9)
    assert tot == Money(109)

    order = Order("X", "c1", items, "NY", NOON, subtotal, tax, tot)
    assert f"Total  {tot}" in render_receipt(order)
    assert f"  {tax}" in render_receipt(order).split("Total")[0]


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
