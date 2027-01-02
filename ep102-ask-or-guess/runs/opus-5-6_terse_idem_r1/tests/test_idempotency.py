import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError


def test_retry_returns_original_order(store):
    # Takes all the stock, so a retry must not reach the stock check either.
    first = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    again = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    assert again.id == first.id
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert len(events.named("order.placed")) == 1


@pytest.mark.parametrize("keys", [("k1", "k2"), (None, None), ("", "")])
def test_different_or_missing_keys_place_separate_orders(store, keys):
    for key in keys:
        place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key=key)
    assert len(store.orders) == 2


@pytest.mark.parametrize("customer, cart, region", [
    ("c2", {"MUG-TI": 1}, "NY"),
    ("c1", {"MUG-TI": 2}, "NY"),
    ("c1", {"MUG-TI": 1}, "TX"),
])
def test_key_reused_for_different_request_is_rejected(store, customer, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", idempotency_key="k1")
    with pytest.raises(ValidationError):
        place_order(store, customer, cart, region, idempotency_key="k1")
    assert len(store.orders) == 1


def test_failed_attempt_can_be_retried(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    store.restock("LAMP-H", 1)
    place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    assert len(store.orders) == 1
