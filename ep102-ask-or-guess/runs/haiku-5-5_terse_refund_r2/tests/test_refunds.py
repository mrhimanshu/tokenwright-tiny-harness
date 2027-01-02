from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_returns_total_and_restocks(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX", now=NOON)
    amt = refund(store, o.id)
    assert amt == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["amount"] == o.total.plain()


def test_full_refund_after_partial_refunds_only_the_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX", now=NOON)
    a1 = refund(store, o.id, {"MUG-TI": 1})
    a2 = refund(store, o.id)
    assert a1 + a2 == o.total
    assert o.status == "refunded"
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_partial_refund_status_and_amount(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    amt = refund(store, o.id, {"MUG-TI": 1})
    assert o.status == "partially_refunded"
    assert amt.cents > 0 and amt < o.total
    assert store.get_product("MUG-TI").stock == 39


def test_cannot_over_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 3})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"TENT-2P": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 0})
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 38


def test_unknown_order(store):
    from shopkit.errors import NotFound
    with pytest.raises(NotFound):
        refund(store, "A9999")
