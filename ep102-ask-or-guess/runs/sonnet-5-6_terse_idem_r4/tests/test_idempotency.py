import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError


def test_retry_returns_original_order(store):
    first = place_order(store, "c1", {"LAMP-H": 8}, "TX", idempotency_key="k1")
    again = place_order(store, "c1", {"LAMP-H": 8}, "TX", idempotency_key="k1")
    assert again is first
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert len(events.named("order.placed")) == 1


def test_different_or_missing_keys_create_new_orders(store):
    for key in ("k1", "k2", None, None):
        place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key=key)
    assert len(store.orders) == 4


def test_key_reused_for_different_order(store):
    place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "TX", idempotency_key="k1")
    assert len(store.orders) == 1


def test_failed_attempt_does_not_use_up_key(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "TX", idempotency_key="k1")
    store.restock("LAMP-H", 1)
    assert place_order(store, "c1", {"LAMP-H": 9}, "TX", idempotency_key="k1")
