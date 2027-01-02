import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError


def test_retry_returns_original_without_side_effects(store):
    # Takes all the stock, so a retry must not hit the stock check either.
    first = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    again = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    assert again.id == first.id
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert len(events.named("order.placed")) == 1


@pytest.mark.parametrize("cart, region", [
    ({"MUG-TI": 2}, "NY"),
    ({"MUG-TI": 1, "SOCK-W": 1}, "NY"),
    ({"MUG-TI": 1}, "TX"),
])
def test_reused_key_with_different_request_is_rejected(store, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1")
    with pytest.raises(ValidationError):
        place_order(store, "c1", cart, region, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39


def test_keys_are_per_customer(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1")
    b = place_order(store, "c2", {"SOCK-W": 1}, "TX", idempotency_key="k1")
    assert a.id != b.id


@pytest.mark.parametrize("key", [None, ""])
def test_without_a_key_every_request_creates_an_order(store, key):
    for _ in range(2):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key=key)
    assert len(store.orders) == 2


def test_failed_attempt_does_not_use_up_the_key(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    store.restock("LAMP-H", 5)
    order = place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    assert store.orders == {order.id: order}


def test_retry_after_cancellation_returns_the_cancelled_order(store):
    first = place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1")
    first.status = "cancelled"
    again = place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1")
    assert again.id == first.id
    assert len(store.orders) == 1
