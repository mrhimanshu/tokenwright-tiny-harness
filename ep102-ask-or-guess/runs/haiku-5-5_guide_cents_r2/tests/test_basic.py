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


def test_total_matches_receipt_tax(store):
    # Tax is computed on the subtotal, rounded once (half-up), same as the receipt.
    # Multi-line cart at NY 8.875%: per-line rounding gave 35 + 221 = $2.56,
    # but the receipt taxes the $28.94 subtotal once: $2.57.
    from shopkit import config
    from shopkit.receipt import render_receipt
    o = place_order(store, "c1", {"LAMP-H": 1, "MUG-TI": 1}, "NY", now=NOON)
    assert o.subtotal == Money.from_str("28.94")
    assert o.tax == o.subtotal.times_rate(config.TAX_RATES["NY"])
    assert o.tax == Money(257)
    assert o.total == Money(3151)
    assert "Total  $31.51" in render_receipt(o)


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
