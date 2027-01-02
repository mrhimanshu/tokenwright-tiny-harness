from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money, total
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def order_for(store, cart, region="NY"):
    return place_order(store, "c1", cart, region, now=NOON)


def test_full_refund(store):
    o = order_for(store, {"MUG-TI": 2, "SOCK-W": 1})
    r = refund(store, o.id)
    assert (r.subtotal, r.tax, r.total) == (o.subtotal, o.tax, o.total)
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["total"] == o.total.plain()
    assert len(events.named("stock.restocked")) == 2


def test_partial_refund(store):
    o = order_for(store, {"MUG-TI": 3})
    r = refund(store, o.id, {"MUG-TI": 1})
    assert r.tax == Money(221)  # 24.95 * 8.875% = 2.214
    assert r.total == Money(2716)
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 38


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_piecemeal_refunds_add_up_to_charge(store, region):
    o = order_for(store, {"LAMP-H": 8}, region)
    refunds = [refund(store, o.id, {"LAMP-H": 1}) for _ in range(8)]
    assert total(r.total for r in refunds) == o.total
    assert total(r.tax for r in refunds) == o.tax
    assert o.status == "refunded"


@pytest.mark.parametrize("items", [{}, {"SOCK-W": 1}, {"MUG-TI": 0}, {"MUG-TI": 1.5}, {"MUG-TI": 3}])
def test_bad_items_change_nothing(store, items):
    o = order_for(store, {"MUG-TI": 2})
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 38
    assert events.EVENTS == []


def test_cannot_refund_twice(store):
    o = order_for(store, {"MUG-TI": 1})
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    assert store.get_product("MUG-TI").stock == 40


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
