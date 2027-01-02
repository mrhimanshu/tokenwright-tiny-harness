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


def test_unknown_region_and_sku(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "ZZ", now=NOON)
    with pytest.raises(NotFound):
        place_order(store, "c1", {"NOPE": 1}, "NY", now=NOON)


def test_stock_low_fires_on_crossing_only(store):
    place_order(store, "c1", {"TENT-2P": 8}, "TX", now=NOON)  # 12 -> 4, level 3
    assert events.named("stock.low") == []
    o = place_order(store, "c1", {"TENT-2P": 1}, "TX", now=NOON)  # 4 -> 3, at level
    low = events.named("stock.low")
    assert len(low) == 1
    assert low[0]["sku"] == "TENT-2P"
    assert low[0]["product_name"] == "2-person tent"
    assert low[0]["name"] == "stock.low"
    assert low[0]["stock"] == 3
    assert low[0]["reorder_level"] == 3
    assert low[0]["order_id"] == o.id
    place_order(store, "c1", {"TENT-2P": 1}, "TX", now=NOON)  # 3 -> 2, already low
    assert len(events.named("stock.low")) == 1


def test_stock_low_rearms_after_restock(store):
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=NOON)  # 12 -> 3, fires
    assert len(events.named("stock.low")) == 1
    store.restock("TENT-2P", 10)  # 3 -> 13
    place_order(store, "c1", {"TENT-2P": 10}, "TX", now=NOON)  # 13 -> 3, fires again
    assert len(events.named("stock.low")) == 2


def test_stock_low_at_zero_reorder_level(store):
    place_order(store, "c1", {"LAMP-H": 7}, "TX", now=NOON)  # 8 -> 1, level 0: no
    assert events.named("stock.low") == []
    place_order(store, "c1", {"LAMP-H": 1}, "TX", now=NOON)  # 1 -> 0, fires
    low = events.named("stock.low")
    assert len(low) == 1 and low[0]["sku"] == "LAMP-H" and low[0]["stock"] == 0


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
