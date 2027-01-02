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


def test_out_of_stock(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON)


def test_stock_low_when_level_reached(store):
    place_order(store, "c1", {"TENT-2P": 8, "MUG-TI": 1}, "NY", now=NOON)  # tents: 4 left, level 3
    assert events.named("stock.low") == []
    place_order(store, "c1", {"TENT-2P": 1, "MUG-TI": 1}, "NY", now=NOON)
    assert events.named("stock.low") == [
        {"name": "stock.low", "sku": "TENT-2P", "stock": 3, "reorder_level": 3}
    ]


def test_stock_low_fires_once_until_restocked_above_level(store):
    place_order(store, "c1", {"TENT-2P": 10}, "NY", now=NOON)  # 2 left
    place_order(store, "c1", {"TENT-2P": 1}, "NY", now=NOON)  # 1 left
    store.restock("TENT-2P", 2)  # 3: still low
    place_order(store, "c1", {"TENT-2P": 1}, "NY", now=NOON)
    assert len(events.named("stock.low")) == 1
    store.restock("TENT-2P", 5)  # 7: above the level
    place_order(store, "c1", {"TENT-2P": 5}, "NY", now=NOON)
    assert [e["stock"] for e in events.named("stock.low")] == [2, 2]


def test_stock_low_at_zero_level_means_sold_out(store):
    place_order(store, "c1", {"LAMP-H": 7}, "NY", now=NOON)
    assert events.named("stock.low") == []
    place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON)
    assert [e["sku"] for e in events.named("stock.low")] == ["LAMP-H"]


def test_no_stock_low_when_order_rejected(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"TENT-2P": 10, "LAMP-H": 9}, "NY", now=NOON)
    assert events.EVENTS == []


def test_unknown_region_and_sku(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "ZZ", now=NOON)
    with pytest.raises(NotFound):
        place_order(store, "c1", {"NOPE": 1}, "NY", now=NOON)


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
