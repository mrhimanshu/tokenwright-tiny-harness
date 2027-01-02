import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError


def test_retry_returns_original_even_when_stock_is_gone(store):
    first = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    again = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    assert again is first
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert len(events.named("order.placed")) == 1


def test_cart_order_does_not_matter(store):
    first = place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 2}, "NY", idempotency_key="k1")
    assert place_order(store, "c1", {"SOCK-W": 2, "MUG-TI": 1}, "NY", idempotency_key="k1") is first


def test_key_is_scoped_per_customer(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1")
    b = place_order(store, "c2", {"MUG-TI": 2}, "TX", idempotency_key="k1")
    assert a.id != b.id
    assert store.get_product("MUG-TI").stock == 37


@pytest.mark.parametrize("cart, region", [
    ({"MUG-TI": 2}, "NY"),
    ({"SOCK-W": 1}, "NY"),
    ({"MUG-TI": 1, "SOCK-W": 1}, "NY"),
    ({"MUG-TI": 1}, "TX"),
])
def test_key_reuse_with_different_request_is_rejected(store, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1")
    with pytest.raises(ValidationError):
        place_order(store, "c1", cart, region, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1


def test_failed_call_does_not_use_up_the_key(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    store.restock("LAMP-H", 1)
    assert place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1").id in store.orders


@pytest.mark.parametrize("key", [None, ""])
def test_without_a_key_every_call_is_a_new_order(store, key):
    a = place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key=key)
    b = place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key=key)
    assert a.id != b.id
    assert store.get_product("MUG-TI").stock == 38
