from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import IdempotencyConflict, OutOfStock, ValidationError

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_retry_returns_same_order_without_side_effects(store):
    first = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k1")
    again = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k1")
    assert again is first
    assert store.get_product("MUG-TI").stock == 38  # decremented once, not twice
    assert len(store.orders) == 1
    assert len(events.named("order.placed")) == 1


def test_retry_succeeds_even_if_stock_has_since_run_out(store):
    first = place_order(store, "c1", {"LAMP-H": 8}, "NY", now=NOON, idempotency_key="k2")
    again = place_order(store, "c1", {"LAMP-H": 8}, "NY", now=NOON, idempotency_key="k2")
    assert again is first
    assert store.get_product("LAMP-H").stock == 0


def test_same_key_different_request_is_conflict(store):
    place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k3")
    with pytest.raises(IdempotencyConflict):
        place_order(store, "c1", {"MUG-TI": 3}, "TX", now=NOON, idempotency_key="k3")
    with pytest.raises(IdempotencyConflict):
        place_order(store, "c2", {"MUG-TI": 2}, "TX", now=NOON, idempotency_key="k3")
    with pytest.raises(IdempotencyConflict):
        place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, idempotency_key="k3")
    assert store.get_product("MUG-TI").stock == 38
    assert len(events.named("order.placed")) == 1


def test_conflict_is_a_validation_error():
    assert issubclass(IdempotencyConflict, ValidationError)


def test_cart_key_order_does_not_matter(store):
    a = place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 1}, "OR", now=NOON, idempotency_key="k4")
    b = place_order(store, "c1", {"SOCK-W": 1, "MUG-TI": 1}, "OR", now=NOON, idempotency_key="k4")
    assert a is b


def test_failed_attempt_is_not_recorded(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON, idempotency_key="k5")
    # Retry with a corrected request under the same key is a fresh order, not a conflict.
    o = place_order(store, "c1", {"LAMP-H": 2}, "NY", now=NOON, idempotency_key="k5")
    assert o.id in store.orders
    assert store.get_product("LAMP-H").stock == 6


def test_no_key_keeps_old_behaviour(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    b = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    assert a is not b
    assert store.get_product("MUG-TI").stock == 38
