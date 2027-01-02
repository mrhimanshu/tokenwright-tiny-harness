import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError


def test_retry_returns_original_order(store):
    # Takes all the stock, so the retry must not hit the stock check.
    first = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    again = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    assert again is first
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert len(events.named("order.placed")) == 1


def test_keys_are_scoped_per_customer(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    b = place_order(store, "c2", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    assert a.id != b.id
    assert store.get_product("MUG-TI").stock == 38


@pytest.mark.parametrize("cart, region", [
    ({"MUG-TI": 2}, "TX"),
    ({"SOCK-W": 1}, "TX"),
    ({"MUG-TI": 1, "SOCK-W": 1}, "TX"),
    ({"MUG-TI": 1}, "NY"),
])
def test_key_reuse_with_different_request(store, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    with pytest.raises(ValidationError):
        place_order(store, "c1", cart, region, idempotency_key="k1")
    assert len(store.orders) == 1
    assert len(events.named("order.placed")) == 1


def test_failed_attempt_does_not_use_up_key(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    store.restock("LAMP-H", 1)
    assert place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")


def test_no_key_places_a_new_order_each_time(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "TX")
    b = place_order(store, "c1", {"MUG-TI": 1}, "TX")
    assert a.id != b.id
