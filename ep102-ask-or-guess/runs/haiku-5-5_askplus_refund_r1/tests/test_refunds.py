from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX", now=NOON)
    amount = refund(store, o.id)
    assert amount == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["order_id"] == o.id


def test_partial_then_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    first = refund(store, o.id, {"MUG-TI": 1})
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    assert first == Money(2651)  # 24.95 + 6.25% TX tax (155.94 -> 156), rounded half-up
    refund(store, o.id)  # everything left
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40


def test_cannot_over_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    refund(store, o.id, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id)  # nothing left
    assert store.get_product("MUG-TI").stock == 40


def test_sku_not_on_order(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})
    assert o.status == "placed"


@pytest.mark.parametrize("bad", [0, -1, 1.0, True])
def test_bad_quantity(store, bad):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": bad})
    assert store.get_product("MUG-TI").stock == 39


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")


def test_failed_refund_changes_nothing(store):
    o = place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 1}, "TX", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1, "SOCK-W": 5})
    assert store.get_product("MUG-TI").stock == 39
    assert o.status == "placed"
    assert events.named("order.refunded") == []
