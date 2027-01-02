from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_returns_total_and_restocks(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    amt = refund(store, o.id)
    assert amt == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["amount"] == o.total.plain()


def test_full_refund_twice_is_rejected(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1})


def test_partial_refund_amount_includes_prorated_tax(store):
    o = place_order(store, "c1", {"TENT-2P": 1, "SOCK-W": 3}, "CA", now=NOON)
    amt = refund(store, o.id, {"SOCK-W": 2})
    # 3 socks = 4047c, CA tax 7.25% on the line = 293c; 2 of 3 socks = 2698c + 195c tax
    assert amt == Money(2698 + 195)
    assert o.status == "partially_refunded"
    assert store.get_product("SOCK-W").stock == 100 - 3 + 2


def test_partial_refunds_sum_to_full_order_total(store):
    o = place_order(store, "c1", {"SOCK-W": 3, "LAMP-H": 2}, "NY", now=NOON)
    a = refund(store, o.id, {"SOCK-W": 1})
    b = refund(store, o.id, {"SOCK-W": 2, "LAMP-H": 1})
    c = refund(store, o.id)  # whatever is left
    assert a + b + c == o.total
    assert o.status == "refunded"


def test_over_refund_and_bad_input_rejected(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 3})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"TENT-2P": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 0})
    with pytest.raises(ValidationError):
        refund(store, o.id, {})
    # nothing was changed by the failed attempts
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 38
    assert events.named("order.refunded") == []
