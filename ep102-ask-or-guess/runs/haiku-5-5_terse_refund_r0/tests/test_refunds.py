from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_restocks_and_refunds_total(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    amt = refund(store, o.id)
    assert amt == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["order_id"] == o.id
    assert len(events.named("stock.restocked")) == 2


def test_partial_refund_then_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "TENT-2P": 1}, "CA", now=NOON)
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money.from_str("24.95") + Money(181)  # 24.95 plus 7.25% tax on it
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    rest = refund(store, o.id)
    assert first + rest == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("TENT-2P").stock == 12


def test_cannot_refund_more_than_bought(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    assert store.get_product("MUG-TI").stock == 39


def test_rejects_sku_not_on_order_and_bad_qty(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 0})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1.5})
    assert o.status == "placed"


def test_no_double_full_refund(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "TX", now=NOON)
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    assert store.get_product("LAMP-H").stock == 8


def test_cancelled_order_cannot_be_refunded(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "TX", now=NOON)
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
