from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_restocks_and_refunds_total(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX", now=NOON)
    amount = refund(store, o.id)
    assert amount == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["amount"] == o.total.plain()


def test_partial_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON)
    amount = refund(store, o.id, {"MUG-TI": 1})
    # 24.95 plus NY tax (0.08875) on 24.95 = 2.21 (rounded per line)
    assert amount == Money(2495) + Money(221)
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    assert events.named("stock.restocked")[-1]["qty"] == 1


def test_remaining_refund_after_partial_does_not_exceed_total(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON)
    first = refund(store, o.id, {"MUG-TI": 1})
    second = refund(store, o.id)
    assert first + second == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40


def test_cannot_refund_more_than_remaining(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_bad_requests_change_nothing(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1, "SOCK-W": 1})  # sku not on order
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


def test_cancelled_order_cannot_be_refunded(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
