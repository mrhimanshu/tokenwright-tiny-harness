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


def test_retry_with_same_idempotency_key_returns_original_order(store):
    first = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k-1")
    again = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k-1")
    assert again is first
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 38
    assert len(events.named("order.placed")) == 1


def test_retry_after_stock_sold_out_still_returns_original_order(store):
    first = place_order(store, "c1", {"LAMP-H": 8}, "NY", now=NOON, idempotency_key="k-2")
    again = place_order(store, "c1", {"LAMP-H": 8}, "NY", now=NOON, idempotency_key="k-2")
    assert again is first
    assert store.get_product("LAMP-H").stock == 0


def test_different_idempotency_keys_create_separate_orders(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON, idempotency_key="k-a")
    b = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON, idempotency_key="k-b")
    assert a.id != b.id
    assert store.get_product("MUG-TI").stock == 38


def test_no_idempotency_key_keeps_old_behaviour(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    b = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    assert a.id != b.id


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
