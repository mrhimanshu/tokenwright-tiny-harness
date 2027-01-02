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


def test_stock_low_fires_at_reorder_level_once(store):
    # MUG-TI: stock 40, reorder_level 10. Selling down to exactly 10 alerts.
    place_order(store, "c1", {"MUG-TI": 30}, "TX", now=NOON)
    lows = events.named("stock.low")
    assert len(lows) == 1
    assert (lows[0]["sku"], lows[0]["stock"], lows[0]["reorder_level"]) == ("MUG-TI", 10, 10)
    assert lows[0]["product_name"] == "Titanium mug"
    assert lows[0]["order_id"] == events.named("order.placed")[0]["order_id"]
    # further sales while still low do not repeat the alert
    place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    assert len(events.named("stock.low")) == 1


def test_stock_low_not_fired_above_reorder_level(store):
    place_order(store, "c1", {"MUG-TI": 29}, "TX", now=NOON)  # leaves 11
    assert events.named("stock.low") == []


def test_stock_low_rearms_after_restock(store):
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=NOON)  # leaves 3 == reorder_level
    assert len(events.named("stock.low")) == 1
    store.restock("TENT-2P", 10)  # back to 13, above reorder_level: re-arms
    place_order(store, "c1", {"TENT-2P": 11}, "TX", now=NOON)  # leaves 2
    assert len(events.named("stock.low")) == 2


def test_stock_low_fires_for_already_low_product(store):
    # LAMP-H has reorder_level 0; a sale that takes it from 8 to 0 alerts.
    place_order(store, "c1", {"LAMP-H": 8}, "TX", now=NOON)
    lows = events.named("stock.low")
    assert len(lows) == 1 and lows[0]["stock"] == 0


def test_stock_low_fires_on_first_sale_of_product_seeded_low(store):
    store.get_product("TENT-2P").stock = 3  # already at reorder_level before any sale
    place_order(store, "c1", {"TENT-2P": 1}, "TX", now=NOON)
    assert len(events.named("stock.low")) == 1


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
