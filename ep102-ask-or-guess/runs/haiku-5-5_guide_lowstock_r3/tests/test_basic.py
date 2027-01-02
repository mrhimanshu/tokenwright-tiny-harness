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


def test_stock_low_fires_on_crossing(store):
    # MUG-TI: stock 40, reorder 10. Sell 30 -> 10 (at level) -> fires.
    place_order(store, "c1", {"MUG-TI": 30}, "TX", now=NOON)
    low = events.named("stock.low")
    assert len(low) == 1
    assert low[0]["sku"] == "MUG-TI"
    assert low[0]["stock"] == 10
    assert low[0]["reorder_level"] == 10
    assert low[0]["order_id"] == events.named("order.placed")[0]["order_id"]


def test_stock_low_not_repeated_while_still_low(store):
    place_order(store, "c1", {"MUG-TI": 35}, "TX", now=NOON)  # 40 -> 5, fires
    place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)   # already low, no repeat
    assert len(events.named("stock.low")) == 1


def test_stock_low_not_fired_above_level(store):
    place_order(store, "c1", {"MUG-TI": 5}, "TX", now=NOON)  # 40 -> 35
    assert events.named("stock.low") == []


def test_stock_low_rearms_after_restock(store):
    place_order(store, "c1", {"MUG-TI": 35}, "TX", now=NOON)  # 40 -> 5, fires
    store.restock("MUG-TI", 50)                               # 5 -> 55
    place_order(store, "c1", {"MUG-TI": 46}, "TX", now=NOON)  # 55 -> 9, fires again
    assert len(events.named("stock.low")) == 2


def test_stock_low_at_zero_reorder_level(store):
    # LAMP-H: stock 8, reorder_level 0 -> alert only when it hits zero.
    place_order(store, "c1", {"LAMP-H": 7}, "TX", now=NOON)
    assert events.named("stock.low") == []
    place_order(store, "c1", {"LAMP-H": 1}, "TX", now=NOON)
    assert len(events.named("stock.low")) == 1


def test_stock_low_not_emitted_on_failed_order(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"MUG-TI": 41}, "TX", now=NOON)
    assert events.named("stock.low") == []


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
