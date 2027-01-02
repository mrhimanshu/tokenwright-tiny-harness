import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError


def test_retry_returns_original_order(store):
    # Takes all the stock, so the retry must not be re-checked against it.
    first = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    again = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    assert again is first
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert len(events.named("order.placed")) == 1


@pytest.mark.parametrize("customer, cart, region", [
    ("c2", {"MUG-TI": 1}, "NY"),
    ("c1", {"MUG-TI": 2}, "NY"),
    ("c1", {"MUG-TI": 1}, "CA"),
])
def test_key_reused_for_different_request(store, customer, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1")
    with pytest.raises(ValidationError):
        place_order(store, customer, cart, region, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39


def test_failed_attempt_does_not_use_up_key(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    store.restock("LAMP-H", 1)
    place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    assert len(store.orders) == 1


@pytest.mark.parametrize("key", [None, "", "other"])
def test_without_a_shared_key_orders_are_separate(store, key):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1")
    place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key=key)
    assert len(store.orders) == 2
