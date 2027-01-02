from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def order_for(store, cart, region="NY"):
    return place_order(store, "c1", cart, region, now=NOON)


def test_full_refund(store):
    o = order_for(store, {"MUG-TI": 2, "SOCK-W": 1})
    r = refund(store, o.id)
    assert r.items == {"MUG-TI": 2, "SOCK-W": 1}
    assert r.subtotal == Money(6339)
    assert r.tax == Money(563)  # 63.39 * 0.08875 = 5.6259
    assert r.total == Money(6902)
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert len(events.named("stock.restocked")) == 2
    assert events.named("order.refunded")[0]["total"] == "69.02"


def test_partial_then_rest(store):
    o = order_for(store, {"MUG-TI": 2, "SOCK-W": 1}, "TX")
    refund(store, o.id, {"MUG-TI": 1})
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    r = refund(store, o.id)
    assert r.items == {"MUG-TI": 1, "SOCK-W": 1}
    assert o.status == "refunded"
    with pytest.raises(ValidationError):
        refund(store, o.id)


@pytest.mark.parametrize(
    "items",
    [{}, {"NOPE": 1}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5}, {"MUG-TI": 3},
     {"SOCK-W": 1, "MUG-TI": 3}],
)
def test_bad_request_changes_nothing(store, items):
    o = order_for(store, {"MUG-TI": 2, "SOCK-W": 1})
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed"
    assert o.meta == {}
    assert store.get_product("SOCK-W").stock == 99
    assert events.EVENTS == []


def test_cancelled_and_unknown(store):
    o = order_for(store, {"MUG-TI": 1})
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(NotFound):
        refund(store, "A0")
