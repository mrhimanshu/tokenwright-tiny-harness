from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_equals_order_total(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    sub, tax, tot = refund(store, o.id)
    assert tot == o.total
    assert sub == o.subtotal
    assert o.status == "refunded"
    assert events.named("order.refunded")[0]["order_id"] == o.id


def test_full_refund_twice_fails(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_partial_refund_then_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 3}, "CA", now=NOON)
    _, _, t1 = refund(store, o.id, {"MUG-TI": 1})
    assert o.status == "partially_refunded"
    assert t1 == Money.from_str("24.95") + Money.from_str("1.81")  # 7.25% of 24.95 = 1.81
    _, _, t2 = refund(store, o.id)  # the remaining two
    assert o.status == "refunded"
    assert t1 + t2 == o.total


def test_partial_refund_over_remaining_rejected(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1})
    assert o.status == "refunded"


def test_sku_not_on_order_rejected(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})
    assert o.status == "placed"
    assert events.named("order.refunded") == []


def test_bad_quantity_rejected(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    for bad in (0, -1, 1.0):
        with pytest.raises(ValidationError):
            refund(store, o.id, {"MUG-TI": bad})


def test_cancelled_order_rejected(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
