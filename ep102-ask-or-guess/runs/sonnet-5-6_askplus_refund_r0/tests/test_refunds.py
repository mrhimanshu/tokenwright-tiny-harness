from datetime import datetime, timezone, date

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund
from shopkit.reports import daily_sales, monthly_sales

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def order_for(store, cart, region="NY"):
    return place_order(store, "c1", cart, region, now=NOON)


def test_partial_then_rest(store):
    o = order_for(store, {"MUG-TI": 2, "SOCK-W": 1})
    first = refund(store, o.id, {"MUG-TI": 1})
    assert (first.subtotal, first.tax, first.total) == (Money(2495), Money(221), Money(2716))
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39

    rest = refund(store, o.id)
    assert rest.items == {"MUG-TI": 1, "SOCK-W": 1}
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert len(events.named("order.refunded")) == 2
    assert len(events.named("stock.restocked")) == 3


def test_tax_rounds_half_up(store):
    o = order_for(store, {"TENT-2P": 1, "MUG-TI": 2}, "CA")
    r = refund(store, o.id, {"MUG-TI": 2})
    assert r.tax == Money(362)  # 49.90 * 0.0725 = 3.61775


@pytest.mark.parametrize("items", [
    {}, {"NOPE": 1}, {"MUG-TI": 3}, {"MUG-TI": 0}, {"MUG-TI": -1},
    {"MUG-TI": 1.5}, {"MUG-TI": True}, {"MUG-TI": 1, "SOCK-W": 9},
])
def test_bad_request_changes_nothing(store, items):
    o = order_for(store, {"MUG-TI": 2, "SOCK-W": 1})
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert (o.status, o.refunds, events.EVENTS) == ("placed", [], [])
    assert store.get_product("MUG-TI").stock == 38


def test_cannot_refund_twice_cancelled_or_unknown(store):
    o = order_for(store, {"MUG-TI": 1})
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)

    cancelled = order_for(store, {"MUG-TI": 1})
    cancelled.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, cancelled.id)

    with pytest.raises(NotFound):
        refund(store, "A9999")


def test_reports_are_net_of_refunds(store):
    o = order_for(store, {"MUG-TI": 2}, "OR")
    refund(store, o.id, {"MUG-TI": 1})
    assert daily_sales(store, date(2027, 1, 14)) == (1, Money(2495))
    assert monthly_sales(store, 2027, 1) == (1, Money(2495))
