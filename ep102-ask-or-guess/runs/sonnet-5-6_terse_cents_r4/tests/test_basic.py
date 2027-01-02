from datetime import datetime, timezone, date
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError, NotFound
from shopkit.models import Product
from shopkit.money import Money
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


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_charged_total_matches_receipt(store, region):
    o = place_order(store, "c1", {"TENT-2P": 1, "MUG-TI": 3, "SOCK-W": 3, "LAMP-H": 1}, region, now=NOON)
    receipt = render_receipt(o)
    assert f"  {o.tax}\n" in receipt
    assert receipt.endswith(f"Total  {o.total}")


def test_tax_is_rounded_once_on_subtotal(store):
    # Two lines of 3.99 at 8.875%: rounded per line 0.35 + 0.35 = 0.70; on the subtotal 0.708 -> 0.71.
    store.add_product(Product("LAMP-B", "Head lamp, blue", Money.from_str("3.99"), stock=5))
    o = place_order(store, "c1", {"LAMP-H": 1, "LAMP-B": 1}, "NY", now=NOON)
    assert o.tax == Money(71)
    assert o.total == Money(869)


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
