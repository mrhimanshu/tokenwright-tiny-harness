import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError


def test_retry_returns_original_order(store):
    first = place_order(store, "c1", {"MUG-TI": 2}, "TX", idempotency_key="k1")
    again = place_order(store, "c1", {"MUG-TI": 2}, "TX", idempotency_key="k1")
    assert again is first
    assert len(store.orders) == 1
    assert store.get_product("MUG-TI").stock == 38
    assert len(events.named("order.placed")) == 1


def test_retry_succeeds_after_stock_sold_out(store):
    first = place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1")
    assert place_order(store, "c1", {"LAMP-H": 8}, "NY", idempotency_key="k1") is first


@pytest.mark.parametrize("customer, cart, region", [
    ("c2", {"MUG-TI": 1}, "TX"),
    ("c1", {"MUG-TI": 2}, "TX"),
    ("c1", {"MUG-TI": 1}, "NY"),
])
def test_key_reused_for_different_request(store, customer, cart, region):
    place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key="k1")
    with pytest.raises(ValidationError):
        place_order(store, customer, cart, region, idempotency_key="k1")
    assert len(store.orders) == 1


def test_orders_without_key_or_with_new_key_are_separate(store):
    for key in (None, None, "k1", "k2"):
        place_order(store, "c1", {"MUG-TI": 1}, "TX", idempotency_key=key)
    assert len(store.orders) == 4
