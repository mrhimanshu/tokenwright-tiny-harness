import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError


def test_retry_returns_original_without_side_effects(store):
    # Takes all the stock, so the retry must not be rejected as out of stock.
    first = place_order(store, "c1", {"LAMP-H": 8}, "TX", idempotency_key="k1")
    again = place_order(store, "c1", {"LAMP-H": 8}, "TX", idempotency_key="k1")
    assert again is first
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert len(events.named("order.placed")) == 1


def test_keys_are_scoped_per_customer(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    b = place_order(store, "c2", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    assert a.id != b.id


@pytest.mark.parametrize("cart, region", [({"MUG-TI": 2}, "TX"), ({"MUG-TI": 1}, "NY")])
def test_key_reused_for_different_request(store, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    with pytest.raises(ValidationError):
        place_order(store, "c1", cart, region, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39


def test_failed_request_does_not_use_up_key(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "TX", idempotency_key="k1")
    store.restock("LAMP-H", 1)
    assert place_order(store, "c1", {"LAMP-H": 9}, "TX", idempotency_key="k1")


def test_no_key_always_creates_new_order(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "TX")
    b = place_order(store, "c1", {"MUG-TI": 1}, "TX")
    assert a.id != b.id
