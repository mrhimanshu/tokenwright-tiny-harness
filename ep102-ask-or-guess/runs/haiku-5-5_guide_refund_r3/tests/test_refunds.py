from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_returns_total_tax_included(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    amount = refund(store, o.id)
    assert amount == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["amount"] == o.total.plain()


def test_partial_refund_amount_and_status(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    amount = refund(store, o.id, {"MUG-TI": 1})
    # one mug: 24.95 plus its share of tax (24.95 * 0.0625 = 1.56 after rounding)
    assert amount == Money(2495) + Money(156)
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    ev = events.named("order.refunded")[0]
    assert ev["items"] == {"MUG-TI": 1} and ev["status"] == "partially_refunded"


def test_partials_then_rest_sum_exactly_to_total(store):
    # 3 x 3.99 with NY tax: line tax is 1.06 total, so 1/3 is 0.35 and the rest must add up.
    o = place_order(store, "c1", {"LAMP-H": 3}, "NY", now=NOON)
    a = refund(store, o.id, {"LAMP-H": 1})
    b = refund(store, o.id, {"LAMP-H": 2})
    assert a + b == o.total
    assert o.status == "refunded"
    assert store.get_product("LAMP-H").stock == 8


def test_no_over_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    refund(store, o.id, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id)  # already fully refunded


def test_rejects_bad_input_without_side_effects(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    events.clear()
    bad = [
        {"MUG-TI": 3},
        {"MUG-TI": 0},
        {"MUG-TI": True},
        {"SOCK-W": 1},
        {},
        "MUG-TI",
    ]
    for items in bad:
        with pytest.raises(ValidationError):
            refund(store, o.id, items)
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 38
    assert events.named("order.refunded") == []


def test_cannot_refund_cancelled_order(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON)
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
