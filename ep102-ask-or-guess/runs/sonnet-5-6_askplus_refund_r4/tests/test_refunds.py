from datetime import date, datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money, total
from shopkit.refunds import refund
from shopkit.reports import daily_sales

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def order_for(store, cart, region="NY"):
    return place_order(store, "c1", cart, region, now=NOON)


def test_full_refund(store):
    o = order_for(store, {"MUG-TI": 2, "SOCK-W": 1})
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["amount"] == o.total.plain()
    assert len(events.named("stock.restocked")) == 2


def test_partial_refund_is_goods_plus_tax(store):
    o = order_for(store, {"MUG-TI": 3})
    # 24.95 + 8.875% (2.214...) = 27.16
    assert refund(store, o.id, {"MUG-TI": 1}) == Money(2716)
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 38


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_repeat_refunds_add_up_to_total(store, region):
    o = order_for(store, {"LAMP-H": 8, "SOCK-W": 3}, region)
    amounts = [refund(store, o.id, {"LAMP-H": 1}) for _ in range(8)]
    amounts.append(refund(store, o.id))
    assert total(amounts) == o.total
    assert o.status == "refunded"


@pytest.mark.parametrize("items", [{}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.0},
                                   {"MUG-TI": True}, {"MUG-TI": 3}, {"SOCK-W": 1}, ["MUG-TI"]])
def test_bad_items_change_nothing(store, items):
    o = order_for(store, {"MUG-TI": 2})
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 38
    assert events.EVENTS == []


def test_cannot_over_refund(store):
    o = order_for(store, {"MUG-TI": 2})
    refund(store, o.id, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1})


def test_cancelled_and_unknown_orders(store):
    o = order_for(store, {"MUG-TI": 1})
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(NotFound):
        refund(store, "A9999")


def test_idempotency_key(store):
    o = order_for(store, {"MUG-TI": 3})
    first = refund(store, o.id, {"MUG-TI": 1}, idempotency_key="k1")
    events.clear()
    assert refund(store, o.id, {"MUG-TI": 1}, idempotency_key="k1") == first
    assert events.EVENTS == []
    assert store.get_product("MUG-TI").stock == 38
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2}, idempotency_key="k1")


def test_reports_stay_gross(store):
    o = order_for(store, {"MUG-TI": 1})
    refund(store, o.id)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
