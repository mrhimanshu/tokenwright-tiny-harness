from concurrent.futures import ThreadPoolExecutor

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import IdempotencyConflict, OutOfStock


def test_retry_returns_original_order_once(store):
    cart = {"LAMP-H": 8, "MUG-TI": 1}  # takes all the lamps
    first = place_order(store, "c1", cart, "TX", idempotency_key="k1")
    retry = place_order(store, "c1", dict(reversed(cart.items())), "TX", idempotency_key="k1")
    assert retry is first
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1


@pytest.mark.parametrize("customer, cart, region", [
    ("c2", {"MUG-TI": 1}, "TX"),
    ("c1", {"MUG-TI": 2}, "TX"),
    ("c1", {"MUG-TI": 1}, "NY"),
])
def test_key_reused_for_different_request(store, customer, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    with pytest.raises(IdempotencyConflict):
        place_order(store, customer, cart, region, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1


def test_failed_request_does_not_use_up_key(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "TX", idempotency_key="k1")
    store.restock("LAMP-H", 1)
    place_order(store, "c1", {"LAMP-H": 9}, "TX", idempotency_key="k1")
    assert len(store.orders) == 1


def test_no_key_or_different_keys_make_separate_orders(store):
    for key in (None, None, "k1", "k2"):
        place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key=key)
    assert len(store.orders) == 4


def test_overlapping_retries_create_one_order(store):
    with ThreadPoolExecutor(8) as pool:
        orders = list(pool.map(
            lambda _: place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key="k1"), range(32)))
    assert len({o.id for o in orders}) == 1
    assert store.get_product("MUG-TI").stock == 39
