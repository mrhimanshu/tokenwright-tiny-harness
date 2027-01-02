from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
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
    assert len(events.named("stock.restocked")) == 2
    ev = events.named("order.refunded")[0]
    assert ev["order_id"] == o.id and ev["amount"] == o.total.plain()
    assert ev["items"] == {"MUG-TI": 2, "SOCK-W": 1} and ev["status"] == "refunded"


def test_partial_refund_is_tax_inclusive(store):
    # TX rate 6.25%: 2 x 24.95 = 49.90 subtotal, tax round(4990 * 0.0625) = 312 cents
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.total == Money(5302)
    amount = refund(store, o.id, {"MUG-TI": 1})
    assert amount == Money(2651)  # 24.95 + 1.56 tax
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    assert refund(store, o.id) == Money(2651)  # the other unit gets the other half of the total
    assert o.status == "refunded"


def test_sequential_partials_sum_to_total_then_rejects_more(store):
    o = place_order(store, "c1", {"MUG-TI": 3, "LAMP-H": 2}, "NY", now=NOON)
    parts = [refund(store, o.id, {"MUG-TI": 1}), refund(store, o.id, {"MUG-TI": 1, "LAMP-H": 1})]
    assert o.status == "partially_refunded"
    parts.append(refund(store, o.id))  # everything left
    assert sum((p.cents for p in parts)) == o.total.cents
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("LAMP-H").stock == 8
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1})


def test_cannot_refund_more_than_remaining(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39


def test_bad_input_changes_nothing(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON)
    for bad in ({}, {"SOCK-W": 1}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5}, "MUG-TI"):
        with pytest.raises(ValidationError):
            refund(store, o.id, bad)
    assert o.status == "placed"
    assert o.meta == {}
    assert store.get_product("MUG-TI").stock == 38
    assert events.named("order.refunded") == []
