import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import IdempotencyConflict, OutOfStock
from shopkit.money import Money


def test_retry_returns_original_order_without_side_effects(store):
    first = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX", idempotency_key="k1")
    store.get_product("MUG-TI").price = Money.from_str("99.00")
    again = place_order(store, "c1", {"SOCK-W": 1, "MUG-TI": 2}, "TX", idempotency_key="k1")
    assert again == first
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 38
    assert len(events.named("order.placed")) == 1


def test_retry_succeeds_after_order_took_last_stock(store):
    first = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    assert place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1").id == first.id


@pytest.mark.parametrize("customer, cart, region", [
    ("c2", {"MUG-TI": 1}, "TX"),
    ("c1", {"MUG-TI": 2}, "TX"),
    ("c1", {"MUG-TI": 1}, "CA"),
])
def test_key_reused_for_different_request_is_rejected(store, customer, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    with pytest.raises(IdempotencyConflict):
        place_order(store, customer, cart, region, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1


def test_caller_changing_its_cart_does_not_affect_stored_request(store):
    cart = {"MUG-TI": 1}
    place_order(store, "c1", cart, "TX", idempotency_key="k1")
    cart["MUG-TI"] = 2
    with pytest.raises(IdempotencyConflict):
        place_order(store, "c1", cart, "TX", idempotency_key="k1")


def test_failed_attempt_does_not_use_up_key(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    store.restock("LAMP-H", 5)
    place_order(store, "c1", {"LAMP-H": 9}, "NY", idempotency_key="k1")
    assert len(store.orders) == 1


@pytest.mark.parametrize("keys", [("k1", "k2"), (None, None), ("", "")])
def test_different_or_missing_keys_place_separate_orders(store, keys):
    for key in keys:
        place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key=key)
    assert len(store.orders) == 2
