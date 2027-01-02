from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_restocks_and_marks_refunded(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX", now=NOON)
    amount = refund(store, o.id)
    assert amount == o.total
    assert store.get_order(o.id).status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["order_id"] == o.id


def test_partial_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX", now=NOON)
    amount = refund(store, o.id, {"MUG-TI": 1})
    assert amount == Money(2651)  # $24.95 + 6.25% tax on it
    assert store.get_order(o.id).status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39


def test_partial_then_rest_totals_to_order_total(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX", now=NOON)
    a1 = refund(store, o.id, {"MUG-TI": 1})
    a2 = refund(store, o.id)  # everything left
    assert a1 + a2 == o.total
    assert store.get_order(o.id).status == "refunded"


def test_cannot_over_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    refund(store, o.id, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_bad_input(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})  # not on the order
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 0})
    with pytest.raises(ValidationError):
        refund(store, o.id, {})
    with pytest.raises(NotFound):
        refund(store, "nope")
    # failed calls must not have changed anything
    assert store.get_product("MUG-TI").stock == 38
    assert store.get_order(o.id).status == "placed"
