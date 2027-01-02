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


def _low(store_events):
    return [(e["sku"], e["stock"]) for e in store_events]


def test_stock_low_fires_on_crossing(store):
    # MUG-TI: 40 stock, level 10. Drop to 11 -> no alert; drop to 10 -> alert.
    place_order(store, "c1", {"MUG-TI": 29}, "TX", now=NOON)
    assert events.named("stock.low") == []
    place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    assert _low(events.named("stock.low")) == [("MUG-TI", 10)]


def test_stock_low_no_repeat_while_low(store):
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=NOON)  # 12 -> 3, level 3: alert
    place_order(store, "c1", {"TENT-2P": 1}, "TX", now=NOON)  # 3 -> 2: still low, no repeat
    assert _low(events.named("stock.low")) == [("TENT-2P", 3)]


def test_stock_low_realerts_after_restock(store):
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=NOON)  # alert at 3
    store.restock("TENT-2P", 10)                              # back to 13
    place_order(store, "c1", {"TENT-2P": 10}, "TX", now=NOON)  # 13 -> 3: alert again
    assert _low(events.named("stock.low")) == [("TENT-2P", 3), ("TENT-2P", 3)]


def test_stock_low_untracked_never_alerts(store):
    place_order(store, "c1", {"LAMP-H": 8}, "TX", now=NOON)  # reorder_level 0
    assert store.get_product("LAMP-H").stock == 0
    assert events.named("stock.low") == []


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
