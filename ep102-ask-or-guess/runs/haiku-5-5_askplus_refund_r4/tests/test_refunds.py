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
    # goods 2*24.95 + 13.49 = 63.39; NY tax 8.875% = 5.6262... -> 5.63
    assert amount == Money(6339 + 563)
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert store.get_order(o.id).status == "refunded"
    ev = events.named("order.refunded")
    assert len(ev) == 1 and ev[0]["order_id"] == o.id and ev[0]["amount"] == "69.02"
    assert len(events.named("stock.restocked")) == 2


def test_partial_refund_then_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 3}, "OR", now=NOON)
    assert refund(store, o.id, {"MUG-TI": 1}) == Money(2495)
    assert store.get_order(o.id).status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 38  # 40 - 3 sold + 1 returned
    # Full refund now only covers what's left.
    assert refund(store, o.id) == Money(2495 * 2)
    assert store.get_order(o.id).status == "refunded"
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_cannot_refund_more_than_remaining(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    # Failed refund changes nothing.
    assert store.get_product("MUG-TI").stock == 39
    assert store.get_order(o.id).status == "partially_refunded"


def test_bad_inputs_change_nothing(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 0})
    with pytest.raises(ValidationError):
        refund(store, o.id, {})
    assert store.get_product("MUG-TI").stock == 39
    assert events.named("order.refunded") == []


def test_cancelled_order_cannot_be_refunded(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    store.get_order(o.id).status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
