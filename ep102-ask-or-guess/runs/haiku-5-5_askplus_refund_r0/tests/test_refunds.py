from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_restores_total_and_stock(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    amount = refund(store, o.id)
    assert amount == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["order_id"] == o.id


def test_partial_refunds_sum_to_total(store):
    o = place_order(store, "c1", {"MUG-TI": 3}, "NY", now=NOON)
    a1 = refund(store, o.id, {"MUG-TI": 1})
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 38  # 40 - 3 placed + 1 restocked
    a2 = refund(store, o.id)  # remainder
    assert o.status == "refunded"
    assert a1 + a2 == o.total
    assert store.get_product("MUG-TI").stock == 40


def test_partial_refund_amount_includes_tax(store):
    o = place_order(store, "c1", {"TENT-2P": 1}, "NY", now=NOON)
    amount = refund(store, o.id, {"TENT-2P": 1})
    goods = Money.from_str("189.99")
    assert amount == goods + goods.times_rate("0.08875")


def test_cannot_over_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    refund(store, o.id, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id)  # nothing left
    assert store.get_product("MUG-TI").stock == 40


def test_unknown_sku_and_bad_qty(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"LAMP-H": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 0})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 3})
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 38


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
