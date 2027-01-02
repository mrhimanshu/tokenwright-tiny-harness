from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_returns_total_and_restocks(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["order_id"] == o.id


def test_full_refund_after_partial_returns_remainder(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    part = refund(store, o.id, {"MUG-TI": 1})
    assert o.status == "partially_refunded"
    assert refund(store, o.id) == o.total - part
    assert o.status == "refunded"
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_partial_refund_amount_is_goods_plus_half_up_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON)
    # 49.90 * 0.08875 = 4.428625 -> 4.43 tax
    assert refund(store, o.id, {"MUG-TI": 2}) == Money(4990 + 443)
    assert o.status == "refunded"


def test_partial_refund_restocks_only_those_units(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    assert refund(store, o.id, {"MUG-TI": 1}) == Money(2495)
    assert store.get_product("MUG-TI").stock == 39
    assert o.status == "partially_refunded"


def test_refund_sku_not_on_order(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})


def test_refund_more_than_remaining_counts_earlier_refunds(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    assert store.get_product("MUG-TI").stock == 39  # failed refund changed nothing
    assert o.status == "partially_refunded"


def test_bad_quantities_rejected(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    for bad in ({"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.0}, {}):
        with pytest.raises(ValidationError):
            refund(store, o.id, bad)


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "NOPE")
