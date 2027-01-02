from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_restocks_and_marks_refunded(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    amount = refund(store, o.id)
    assert amount == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    ev = events.named("order.refunded")[0]
    assert ev["order_id"] == o.id and ev["status"] == "refunded"


def test_partial_refund_then_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX", now=NOON)
    first = refund(store, o.id, {"MUG-TI": 1})
    assert o.status == "partially_refunded"
    assert first == Money.from_str("24.95") + Money.from_str("24.95").times_rate("0.0625")
    assert store.get_product("MUG-TI").stock == 39

    refund(store, o.id)  # everything still unrefunded: 1 mug + 1 sock
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100


def test_cannot_over_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id)  # nothing left


def test_bad_items_change_nothing(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1, "SOCK-W": 1})  # SOCK-W not on order
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 3})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 0})
    with pytest.raises(ValidationError):
        refund(store, o.id, {})
    assert store.get_product("MUG-TI").stock == 38
    assert o.status == "placed"
    assert events.named("order.refunded") == []


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
