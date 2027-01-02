from datetime import datetime, timedelta, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def order(store, cart=None, customer="c1", region="TX", key="k1", now=NOON):
    return place_order(store, customer, cart or {"LAMP-H": 8}, region, now=now, idempotency_key=key)


def test_retry_returns_original_even_when_stock_is_gone(store):
    first = order(store)
    again = order(store, now=NOON + timedelta(minutes=5))
    assert again is first
    assert len(store.orders) == 1
    assert store.get_product("LAMP-H").stock == 0
    assert len(events.named("order.placed")) == 1


@pytest.mark.parametrize("change", [{"cart": {"MUG-TI": 1}}, {"region": "NY"}])
def test_key_reused_with_different_request(store, change):
    order(store)
    with pytest.raises(ValidationError):
        order(store, **change)
    assert len(store.orders) == 1


def test_keys_are_per_customer(store):
    a = order(store, {"MUG-TI": 1})
    b = order(store, {"MUG-TI": 1}, customer="c2")
    assert a.id != b.id


def test_no_key_always_creates(store):
    a = order(store, {"MUG-TI": 1}, key=None)
    b = order(store, {"MUG-TI": 1}, key=None)
    assert a.id != b.id


def test_failed_attempt_can_be_retried(store):
    with pytest.raises(OutOfStock):
        order(store, {"LAMP-H": 9})
    store.restock("LAMP-H", 1)
    assert order(store, {"LAMP-H": 9}).id in store.orders


def test_key_expires(store):
    a = order(store, {"MUG-TI": 1})
    assert order(store, {"MUG-TI": 1}, now=NOON + timedelta(hours=23)) is a
    b = order(store, {"MUG-TI": 1}, now=NOON + timedelta(hours=24))
    assert b.id != a.id
