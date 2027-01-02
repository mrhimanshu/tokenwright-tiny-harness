from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_returns_exact_total_and_restocks(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "TENT-2P": 1}, "NY", now=NOON)
    events.clear()
    amount = refund(store, o.id)
    assert amount == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("TENT-2P").stock == 12
    assert len(events.named("stock.restocked")) == 2
    ev = events.named("order.refunded")
    assert len(ev) == 1
    assert ev[0]["order_id"] == o.id
    assert ev[0]["amount"] == o.total.plain()
    assert ev[0]["status"] == "refunded"


def test_partial_refund_includes_tax_and_rounds_consistently(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)  # total 53.02
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money(2651)  # half of 53.02, rounded half-up
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    rest = refund(store, o.id)  # everything left
    assert first + rest == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40


def test_refund_never_exceeds_what_was_paid(store):
    o = place_order(store, "c1", {"SOCK-W": 3, "LAMP-H": 2}, "CA", now=NOON)
    total = Money(0)
    for sku in ["SOCK-W", "SOCK-W", "SOCK-W", "LAMP-H", "LAMP-H"]:
        total = total + refund(store, o.id, {sku: 1})
    assert total == o.total
    assert o.status == "refunded"


def test_over_refund_and_double_refund_rejected(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    assert store.get_product("MUG-TI").stock == 40  # no stock moved on rejected calls


def test_bad_items_rejected_without_side_effects(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON)
    events.clear()
    for bad in [{}, {"SOCK-W": 1}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.0}, {"MUG-TI": True}, "MUG-TI"]:
        with pytest.raises(ValidationError):
            refund(store, o.id, bad)
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 39
    assert events.named("order.refunded") == []


def test_cancelled_and_unknown_orders(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON)
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(NotFound):
        refund(store, "nope")
