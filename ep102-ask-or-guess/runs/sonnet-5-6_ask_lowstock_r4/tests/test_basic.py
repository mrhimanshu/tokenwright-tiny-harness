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


@pytest.mark.parametrize("qty, low", [(8, False), (9, True), (10, True)])
def test_stock_low_at_or_below_reorder_level(store, qty, low):
    place_order(store, "c1", {"TENT-2P": qty}, "TX", now=NOON)  # stock 12, level 3
    expected = [{"name": "stock.low", "sku": "TENT-2P", "stock": 12 - qty, "reorder_level": 3}]
    assert events.named("stock.low") == (expected if low else [])


def test_stock_low_repeats_while_low(store):
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=NOON)
    place_order(store, "c2", {"TENT-2P": 1}, "TX", now=NOON)
    assert [e["stock"] for e in events.named("stock.low")] == [3, 2]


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
