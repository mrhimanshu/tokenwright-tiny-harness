import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import IdempotencyConflict, OutOfStock
from shopkit.money import Money


def test_retry_returns_original_order_without_side_effects(store):
    first = place_order(store, "c1", {"LAMP-H": 8, "MUG-TI": 1}, "NY", idempotency_key="k1")
    # Price changed and stock ran out since: the retry must still succeed.
    store.get_product("LAMP-H").price = Money.from_str("9.99")
    total = first.total
    again = place_order(store, "c1", {"MUG-TI": 1, "LAMP-H": 8}, "NY", idempotency_key="k1")
    assert again.id == first.id
    assert again.total == total
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1


@pytest.mark.parametrize("customer, cart, region", [
    ("c2", {"MUG-TI": 1}, "NY"),
    ("c1", {"MUG-TI": 2}, "NY"),
    ("c1", {"MUG-TI": 1}, "CA"),
])
def test_key_reused_for_different_request_is_rejected(store, customer, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1")
    with pytest.raises(IdempotencyConflict):
        place_order(store, customer, cart, region, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1


def test_failed_attempt_does_not_use_up_the_key(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    store.restock("LAMP-H", 1)
    place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    assert len(store.orders) == 1


@pytest.mark.parametrize("keys", [("k1", "k2"), (None, None), ("", "")])
def test_different_or_missing_keys_place_separate_orders(store, keys):
    for key in keys:
        place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key=key)
    assert len(store.orders) == 2


def test_overlapping_retries_place_one_order(store, monkeypatch):
    # Hold the first request mid-checkout long enough for the others to arrive.
    real_get, pause = store.get_product, threading.Event()

    def slow_get(sku):
        pause.wait(0.05)
        return real_get(sku)

    monkeypatch.setattr(store, "get_product", slow_get)
    with ThreadPoolExecutor(4) as pool:
        futures = [
            pool.submit(place_order, store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1")
            for _ in range(4)
        ]
        ids = {f.result().id for f in futures}
    assert len(ids) == 1
    assert len(store.orders) == 1
    assert real_get("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1
