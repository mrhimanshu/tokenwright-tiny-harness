from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def _order(store, cart={"MUG-TI": 2, "SOCK-W": 1}, region="NY"):
    return place_order(store, "c1", dict(cart), region, now=NOON)


def test_full_refund_returns_total_and_restocks(store):
    o = _order(store)
    assert store.get_product("MUG-TI").stock == 38
    amount = refund(store, o.id)
    assert amount == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["order_id"] == o.id


def test_partial_refund_goods_plus_half_up_tax(store):
    o = _order(store, {"MUG-TI": 2}, region="NY")
    # 24.95 goods, NY 8.875% -> 2.214... -> 2.21 tax
    amount = refund(store, o.id, {"MUG-TI": 1})
    assert amount == Money(2495) + Money(221)
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39


def test_partial_then_rest_reconciles_to_total(store):
    o = _order(store)
    a1 = refund(store, o.id, {"MUG-TI": 1})
    assert o.status == "partially_refunded"
    a2 = refund(store, o.id)  # everything still refundable
    assert o.status == "refunded"
    assert a1 + a2 == o.total
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100


def test_cannot_refund_more_than_bought_counting_earlier_refunds(store):
    o = _order(store)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    # nothing changed by the failed attempt
    assert store.get_product("MUG-TI").stock == 39
    assert o.status == "partially_refunded"


def test_sku_not_on_order(store):
    o = _order(store)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"LAMP-H": 1})


def test_bad_quantities_rejected(store):
    o = _order(store)
    for bad in [0, -1, 1.5, "1"]:
        with pytest.raises(ValidationError):
            refund(store, o.id, {"MUG-TI": bad})
    assert store.get_product("MUG-TI").stock == 38


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "NOPE")


def test_nothing_left_to_refund(store):
    o = _order(store)
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
