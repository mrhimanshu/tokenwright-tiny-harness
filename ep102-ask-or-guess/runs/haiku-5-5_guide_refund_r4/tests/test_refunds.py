from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError, NotFound
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def _order(store, cart, region="NY"):
    return place_order(store, "c1", cart, region, now=NOON)


def test_full_refund_returns_total_and_restocks(store):
    o = _order(store, {"MUG-TI": 2, "SOCK-W": 3}, "NY")
    events.clear()
    amt = refund(store, o.id)
    assert amt == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    ev = events.named("order.refunded")
    assert len(ev) == 1 and ev[0]["amount"] == o.total.plain() and ev[0]["status"] == "refunded"
    assert len(events.named("stock.restocked")) == 2


def test_full_refund_twice_is_rejected(store):
    o = _order(store, {"MUG-TI": 1}, "NY")
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    assert store.get_product("MUG-TI").stock == 40


def test_partial_refund_includes_tax(store):
    o = _order(store, {"TENT-2P": 1, "MUG-TI": 2}, "NY")
    events.clear()
    amt = refund(store, o.id, {"TENT-2P": 1})
    assert o.status == "partially_refunded"
    assert store.get_product("TENT-2P").stock == 12
    assert store.get_product("MUG-TI").stock == 38  # untouched
    # tent's share of tax: 18999 * 0.08875 ~ 1686; must be >0 and the amount = price + tax share
    assert amt.cents > Money.from_str("189.99").cents
    assert amt < o.total


def test_partial_refunds_sum_exactly_to_total(store):
    o = _order(store, {"SOCK-W": 3, "MUG-TI": 1, "LAMP-H": 2}, "NY")
    parts = [
        refund(store, o.id, {"SOCK-W": 1}),
        refund(store, o.id, {"SOCK-W": 2, "LAMP-H": 1}),
    ]
    assert o.status == "partially_refunded"
    last = refund(store, o.id, {"LAMP-H": 1, "MUG-TI": 1})
    assert o.status == "refunded"
    assert sum((p.cents for p in parts + [last])) == o.total.cents
    assert store.get_product("SOCK-W").stock == 100
    assert store.get_product("LAMP-H").stock == 8
    assert store.get_product("MUG-TI").stock == 40


def test_refund_remaining_after_partial(store):
    o = _order(store, {"SOCK-W": 2, "MUG-TI": 1}, "TX")
    first = refund(store, o.id, {"SOCK-W": 1})
    rest = refund(store, o.id)
    assert first.cents + rest.cents == o.total.cents
    assert o.status == "refunded"


def test_over_refund_rejected_without_side_effects(store):
    o = _order(store, {"MUG-TI": 2, "SOCK-W": 1}, "OR")
    refund(store, o.id, {"MUG-TI": 1})
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1, "MUG-TI": 2})  # MUG-TI only has 1 left
    assert store.get_product("SOCK-W").stock == 99  # still sold, not restocked
    assert store.get_product("MUG-TI").stock == 39
    assert o.status == "partially_refunded"
    assert events.named("order.refunded") == []


def test_sku_not_on_order_rejected(store):
    o = _order(store, {"MUG-TI": 1}, "NY")
    with pytest.raises(ValidationError):
        refund(store, o.id, {"TENT-2P": 1})


def test_bad_quantities_rejected(store):
    o = _order(store, {"MUG-TI": 1}, "NY")
    for bad in ({"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.0}, {}):
        with pytest.raises(ValidationError):
            refund(store, o.id, bad)
    assert o.status == "placed"


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "nope")


def test_cancelled_order_cannot_be_refunded(store):
    o = _order(store, {"MUG-TI": 1}, "NY")
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_tax_zero_region(store):
    o = _order(store, {"TENT-2P": 1}, "OR")
    assert refund(store, o.id) == Money.from_str("189.99")
