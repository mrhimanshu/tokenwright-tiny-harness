import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import IdempotencyConflict, OutOfStock


def test_retry_returns_original_order_once(store):
    first = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    # Stock is now zero: the retry must still succeed.
    again = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    assert again is first
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert len(events.named("order.placed")) == 1


@pytest.mark.parametrize("customer, cart, region", [
    ("c2", {"MUG-TI": 1}, "NY"),
    ("c1", {"MUG-TI": 2}, "NY"),
    ("c1", {"MUG-TI": 1}, "TX"),
])
def test_key_reused_for_different_request(store, customer, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1")
    with pytest.raises(IdempotencyConflict):
        place_order(store, customer, cart, region, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1


def test_failed_request_does_not_use_up_key(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    store.restock("LAMP-H", 1)
    place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    assert len(store.orders) == 1


def test_no_key_or_new_key_creates_new_order(store):
    for key in (None, None, "k1", "k2"):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key=key)
    assert len(store.orders) == 4


def test_concurrent_retries_create_one_order(store, monkeypatch):
    save = store.save_order

    def slow_save(order):
        time.sleep(0.05)  # widen the window between key lookup and key record
        save(order)

    monkeypatch.setattr(store, "save_order", slow_save)
    with ThreadPoolExecutor(8) as pool:
        orders = list(pool.map(
            lambda _: place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1"), range(8)))
    assert len({o.id for o in orders}) == 1
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1
