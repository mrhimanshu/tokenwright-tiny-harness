from datetime import datetime, timedelta, timezone
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import IdempotencyConflict, OutOfStock
from shopkit.money import Money

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_retry_returns_original_order_without_side_effects(store):
    # Takes all the stock, so the retry must not be re-checked against what's left.
    first = place_order(store, "c1", {"LAMP-H": 8, "MUG-TI": 1}, "NY", now=NOON, idempotency_key="k1")
    store.get_product("LAMP-H").price = Money.from_str("5.00")
    total = first.total
    again = place_order(
        store, "c1", {"MUG-TI": 1, "LAMP-H": 8}, "NY", now=NOON + timedelta(minutes=5), idempotency_key="k1"
    )
    assert again.id == first.id
    assert again.total == total
    assert again.created_at == NOON
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1


@pytest.mark.parametrize("customer, cart, region", [
    ("c2", {"MUG-TI": 1}, "NY"),
    ("c1", {"MUG-TI": 2}, "NY"),
    ("c1", {"MUG-TI": 1}, "CA"),
])
def test_key_reused_for_different_request_is_rejected(store, customer, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, idempotency_key="k1")
    with pytest.raises(IdempotencyConflict):
        place_order(store, customer, cart, region, now=NOON, idempotency_key="k1")
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 39
    assert len(events.named("order.placed")) == 1


def test_changing_the_cart_after_the_call_does_not_change_the_recorded_request(store):
    cart = {"MUG-TI": 1}
    place_order(store, "c1", cart, "NY", now=NOON, idempotency_key="k1")
    cart["MUG-TI"] = 2
    with pytest.raises(IdempotencyConflict):
        place_order(store, "c1", cart, "NY", now=NOON, idempotency_key="k1")


def test_failed_attempt_does_not_use_up_the_key(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON, idempotency_key="k1")
    store.restock("LAMP-H", 1)
    order = place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON, idempotency_key="k1")
    assert store.orders == {order.id: order}


@pytest.mark.parametrize("keys", [("k1", "k2"), (None, None), ("", "")])
def test_different_or_missing_keys_make_separate_orders(store, keys):
    for key in keys:
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, idempotency_key=key)
    assert len(store.orders) == 2
