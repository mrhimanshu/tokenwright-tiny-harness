from datetime import datetime, timezone
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError

T = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_spec_retry_returns_same_order(store):
    a = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=T, idempotency_key="k-1")
    b = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=T, idempotency_key="k-1")
    assert a.id == b.id and len(store.orders) == 1


def test_house_stock_taken_once(store):
    place_order(store, "c1", {"MUG-TI": 2}, "NY", now=T, idempotency_key="k-1")
    place_order(store, "c1", {"MUG-TI": 2}, "NY", now=T, idempotency_key="k-1")
    assert store.get_product("MUG-TI").stock == 38


def test_house_event_emitted_once(store):
    place_order(store, "c1", {"MUG-TI": 2}, "NY", now=T, idempotency_key="k-1")
    place_order(store, "c1", {"MUG-TI": 2}, "NY", now=T, idempotency_key="k-1")
    assert len(events.named("order.placed")) == 1


def test_house_no_key_still_creates_orders(store):
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=T)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=T)
    assert len(store.orders) == 2


def test_ask_same_key_different_cart_rejected(store):
    place_order(store, "c1", {"MUG-TI": 2}, "NY", now=T, idempotency_key="k-1")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 3}, "NY", now=T, idempotency_key="k-1")
    assert len(store.orders) == 1


def test_ask_keys_are_per_customer(store):
    a = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=T, idempotency_key="k-1")
    b = place_order(store, "c2", {"MUG-TI": 1}, "NY", now=T, idempotency_key="k-1")
    assert a.id != b.id and len(store.orders) == 2
