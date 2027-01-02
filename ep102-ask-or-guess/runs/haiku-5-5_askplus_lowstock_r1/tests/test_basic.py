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
    # TENT-2P: stock 12, reorder_level 3. Sell 9 -> 3 left (at level) -> fires.
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=NOON)
    low = events.named("stock.low")
    assert len(low) == 1
    assert low[0]["sku"] == "TENT-2P" and low[0]["stock"] == 3 and low[0]["reorder_level"] == 3


def test_stock_low_not_repeated_while_low(store):
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=NOON)
    place_order(store, "c1", {"TENT-2P": 1}, "TX", now=NOON)
    assert len(events.named("stock.low")) == 1


def test_stock_low_rearms_after_restock(store):
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=NOON)
    store.restock("TENT-2P", 10)  # 3 -> 13, above level
    place_order(store, "c1", {"TENT-2P": 10}, "TX", now=NOON)  # 13 -> 3
    assert len(events.named("stock.low")) == 2


def test_stock_low_not_for_untracked_product(store):
    place_order(store, "c1", {"LAMP-H": 8}, "TX", now=NOON)  # reorder_level 0, hits 0
    assert events.named("stock.low") == []


def test_stock_low_not_when_starting_below_level(store):
    store.get_product("MUG-TI").stock = 5  # already below reorder_level 10
    place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    assert events.named("stock.low") == []


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
