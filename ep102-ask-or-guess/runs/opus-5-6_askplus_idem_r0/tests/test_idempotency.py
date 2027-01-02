import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError


def test_retry_returns_original_without_side_effects(store):
    first = place_order(store, "c1", {"LAMP-H": 8, "MUG-TI": 1}, "NY", idempotency_key="k")
    # All lamps are now sold, so this also checks that a retry skips the stock check.
    again = place_order(store, "c1", {"MUG-TI": 1, "LAMP-H": 8}, "NY", idempotency_key="k")
    assert again is first
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1


@pytest.mark.parametrize("cart, region", [
    ({"MUG-TI": 2}, "NY"),
    ({"SOCK-W": 1}, "NY"),
    ({"MUG-TI": 1}, "CA"),
])
def test_key_reused_for_different_request_is_rejected(store, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k")
    with pytest.raises(ValidationError):
        place_order(store, "c1", cart, region, idempotency_key="k")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1


def test_keys_are_per_customer(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k")
    b = place_order(store, "c2", {"MUG-TI": 1}, "NY", idempotency_key="k")
    assert a.id != b.id
    assert b.customer_id == "c2"


@pytest.mark.parametrize("key", [None, ""])
def test_without_key_every_call_places_an_order(store, key):
    for _ in range(2):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key=key)
    assert len(store.orders) == 2


def test_failed_attempt_can_be_retried(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k")
    store.restock("LAMP-H", 1)
    order = place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k")
    assert store.orders == {order.id: order}


def test_retry_after_cancellation_returns_cancelled_order(store):
    first = place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k")
    first.status = "cancelled"
    again = place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k")
    assert again is first
    assert again.status == "cancelled"
    assert len(store.orders) == 1


def test_concurrent_retries_place_one_order(store, monkeypatch):
    save = store.save_order

    def slow_save(order):
        time.sleep(0.05)  # hold the window between lookup and save open
        save(order)

    monkeypatch.setattr(store, "save_order", slow_save)
    with ThreadPoolExecutor(4) as pool:
        futures = [
            pool.submit(place_order, store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k")
            for _ in range(4)
        ]
        ids = {f.result().id for f in futures}
    assert len(ids) == len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1
