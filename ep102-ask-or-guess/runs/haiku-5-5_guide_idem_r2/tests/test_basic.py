from datetime import datetime, timezone, date
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import IdempotencyConflict, OutOfStock, ValidationError, NotFound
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


def test_retry_with_same_key_returns_same_order(store):
    o1 = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k1")
    o2 = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k1")
    assert o1 is o2
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 38  # decremented once
    assert len(events.named("order.placed")) == 1


def test_retry_after_time_passes_still_returns_original(store):
    o1 = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k1")
    later = datetime(2027, 1, 15, 9, 0, tzinfo=timezone.utc)
    o2 = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=later, idempotency_key="k1")
    assert o2.id == o1.id and o2.created_at == NOON


def test_retry_succeeds_even_if_stock_now_gone(store):
    place_order(store, "c1", {"LAMP-H": 8}, "NY", now=NOON, idempotency_key="k1")
    o = place_order(store, "c1", {"LAMP-H": 8}, "NY", now=NOON, idempotency_key="k1")
    assert store.get_product("LAMP-H").stock == 0
    assert len(store.orders) == 1 and o.id in store.orders


def test_same_key_different_cart_is_conflict(store):
    place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k1")
    with pytest.raises(IdempotencyConflict):
        place_order(store, "c1", {"MUG-TI": 3}, "TX", now=NOON, idempotency_key="k1")
    with pytest.raises(IdempotencyConflict):
        place_order(store, "c2", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k1")
    with pytest.raises(IdempotencyConflict):
        place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 38


def test_cart_order_does_not_matter_for_key(store):
    place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 2}, "TX", now=NOON, idempotency_key="k1")
    o = place_order(store, "c1", {"SOCK-W": 2, "MUG-TI": 1}, "TX", now=NOON, idempotency_key="k1")
    assert len(store.orders) == 1 and o.id in store.orders


def test_failed_attempt_is_not_recorded(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON, idempotency_key="k1")
    store.get_product("LAMP-H").stock = 20
    o = place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON, idempotency_key="k1")
    assert o.id in store.orders and store.get_product("LAMP-H").stock == 11


def test_different_keys_make_different_orders(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON, idempotency_key="k1")
    b = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON, idempotency_key="k2")
    assert a.id != b.id


def test_no_key_keeps_old_behaviour(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    b = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    assert a.id != b.id


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
