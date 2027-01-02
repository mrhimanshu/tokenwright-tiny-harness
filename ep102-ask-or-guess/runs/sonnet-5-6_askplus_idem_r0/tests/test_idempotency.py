import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError


def test_retry_returns_original_order(store):
    cart = {"LAMP-H": 8}  # takes all the stock: the retry must not be re-checked
    first = place_order(store, "c1", cart, "TX", idempotency_key="k1")
    again = place_order(store, "c1", dict(cart), "TX", idempotency_key="k1")
    assert again is first
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert len(events.named("order.placed")) == 1


@pytest.mark.parametrize("cart, region", [({"MUG-TI": 2}, "TX"), ({"MUG-TI": 1}, "NY")])
def test_key_reused_for_different_order_is_rejected(store, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    with pytest.raises(ValidationError):
        place_order(store, "c1", cart, region, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39


def test_keys_are_per_customer(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    b = place_order(store, "c2", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    assert a.id != b.id


def test_no_key_always_creates_an_order(store):
    place_order(store, "c1", {"MUG-TI": 1}, "TX")
    place_order(store, "c1", {"MUG-TI": 1}, "TX")
    assert len(store.orders) == 2


def test_failed_attempt_can_be_retried(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "TX", idempotency_key="k1")
    store.restock("LAMP-H", 1)
    place_order(store, "c1", {"LAMP-H": 9}, "TX", idempotency_key="k1")
    assert len(store.orders) == 1
