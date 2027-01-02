from datetime import datetime, timezone, date
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError, NotFound
from shopkit.money import Money
from shopkit.models import Product
from shopkit.pricing import tax_rate
from shopkit.receipt import render_receipt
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


def test_charged_total_matches_receipt(store):
    # Several lines at $10.05: tax must be computed once on the subtotal (as the
    # receipt does), not rounded per line, or the charge drifts a cent from the receipt.
    for sku in ["CAP-A", "CAP-B", "CAP-C"]:
        store.add_product(Product(sku, "Cap", Money(1005), stock=50))
    cart = {"CAP-A": 1, "CAP-B": 1, "CAP-C": 1}
    for region in ["NY", "CA", "TX", "OR"]:
        o = place_order(store, "c1", cart, region, now=NOON)
        assert o.tax == o.subtotal.times_rate(tax_rate(region)), region
        assert o.total == o.subtotal + o.tax, region
        assert f"Total  {o.total}" in render_receipt(o), region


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
