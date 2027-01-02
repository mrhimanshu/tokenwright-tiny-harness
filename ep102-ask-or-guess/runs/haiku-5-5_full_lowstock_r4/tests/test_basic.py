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


def _low():
    return [(e["sku"], e["stock"]) for e in events.named("stock.low")]


def test_stock_low_fires_on_crossing(store):
    # MUG-TI: stock 40, reorder_level 10
    place_order(store, "c1", {"MUG-TI": 29}, "TX", now=NOON)  # 40 -> 11, still above
    assert _low() == []
    place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)   # 11 -> 10, crosses (<=)
    assert _low() == [("MUG-TI", 10)]


def test_stock_low_no_repeat_while_low(store):
    place_order(store, "c1", {"TENT-2P": 10}, "TX", now=NOON)  # 12 -> 2, crosses
    place_order(store, "c1", {"TENT-2P": 1}, "TX", now=NOON)   # 2 -> 1, still low
    assert _low() == [("TENT-2P", 2)]


def test_stock_low_realerts_after_restock(store):
    place_order(store, "c1", {"TENT-2P": 10}, "TX", now=NOON)  # crosses, alert
    store.restock("TENT-2P", 20)                               # 2 -> 22, above level
    place_order(store, "c1", {"TENT-2P": 20}, "TX", now=NOON)  # 22 -> 2, crosses again
    assert _low() == [("TENT-2P", 2), ("TENT-2P", 2)]


def test_stock_low_never_for_untracked(store):
    place_order(store, "c1", {"LAMP-H": 8}, "TX", now=NOON)    # reorder_level 0
    assert _low() == []


def test_stock_low_not_emitted_when_order_fails(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"TENT-2P": 13}, "TX", now=NOON)
    assert _low() == []


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
