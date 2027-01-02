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
    events.clear()
    amt = refund(store, o.id)
    assert amt == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["order_id"] == o.id
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_partial_refund_goods_plus_half_up_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON)
    amt = refund(store, o.id, {"MUG-TI": 1})
    goods = Money.from_str("24.95")
    assert amt == goods + goods.times_rate("0.08875")
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39


def test_partial_then_rest_is_refunded(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "LAMP-H": 1}, "OR", now=NOON)
    first = refund(store, o.id, {"MUG-TI": 1})
    rest = refund(store, o.id)
    assert first == Money.from_str("24.95")
    assert rest == o.total - first
    assert o.status == "refunded"
    assert o.refunded_total == o.total


def test_over_refund_counts_earlier_refunds(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    assert store.get_product("MUG-TI").stock == 39  # nothing changed


def test_sku_not_on_order(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})
    assert o.status == "placed"


def test_bad_quantities_rejected(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    for bad in ({"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5}, {}):
        with pytest.raises(ValidationError):
            refund(store, o.id, bad)
    assert store.get_product("MUG-TI").stock == 39


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
