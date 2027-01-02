from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_restocks_and_marks_refunded(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    events.clear()
    amount = refund(store, o.id)
    assert amount == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["order_id"] == o.id
    assert len(events.named("stock.restocked")) == 2


def test_partial_refund_then_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "CA", now=NOON)
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money.from_str("24.95") + Money.from_str("24.95").times_rate("0.0725")
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39

    second = refund(store, o.id, {"MUG-TI": 1})
    assert o.status == "partially_refunded"

    rest = refund(store, o.id)  # everything left: one pair of socks
    assert o.status == "refunded"
    assert store.get_product("SOCK-W").stock == 100
    assert first + second + rest == o.total  # refunds reconcile to what was charged


def test_cannot_refund_more_than_remaining(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})


def test_sku_not_on_order(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})


def test_bad_quantities(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    for bad in (0, -1, 1.0, "1"):
        with pytest.raises(ValidationError):
            refund(store, o.id, {"MUG-TI": bad})
    with pytest.raises(ValidationError):
        refund(store, o.id, {})
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 39


def test_double_full_refund_rejected(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_cancelled_order_rejected(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")


def test_unknown_region_blocks_refund_without_side_effects(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    o.region = "ZZ"
    with pytest.raises(ValidationError):
        refund(store, o.id)
    assert store.get_product("MUG-TI").stock == 39
    assert o.status == "placed"
