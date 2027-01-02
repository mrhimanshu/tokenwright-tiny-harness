from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_restocks_and_matches_total(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    amount = refund(store, o.id)
    assert amount == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["order_id"] == o.id


def test_partial_then_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX", now=NOON)
    a1 = refund(store, o.id, {"MUG-TI": 1})
    assert a1 == Money.from_str("24.95") + Money.from_str("24.95").times_rate("0.0625")
    assert o.status == "partially_refunded"
    refund(store, o.id)  # everything still outstanding
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100


def test_cannot_refund_more_than_remaining(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39


def test_unknown_sku_and_double_full_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    assert store.get_product("MUG-TI").stock == 40
