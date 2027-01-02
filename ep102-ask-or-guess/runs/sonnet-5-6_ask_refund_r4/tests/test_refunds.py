from datetime import date, datetime, timezone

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


def test_full_refund_returns_what_was_charged_and_restocks(store):
    o = order_for(store, {"MUG-TI": 2, "SOCK-W": 3})
    r = refund(store, o.id)
    assert (r.subtotal, r.tax, r.total) == (o.subtotal, o.tax, o.total)
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["total"] == o.total.plain()
    assert len(events.named("stock.restocked")) == 2


def test_partial_then_rest(store):
    o = order_for(store, {"MUG-TI": 3})
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first.tax == Money(221)  # 24.95 * 0.08875 = 2.214
    assert o.status == "partially_refunded"
    rest = refund(store, o.id)
    assert rest.items == {"MUG-TI": 2}
    assert rest.tax == Money(443)  # 49.90 * 0.08875 = 4.429
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40


@pytest.mark.parametrize("items", [{}, {"MUG-TI": 0}, {"MUG-TI": 3}, {"SOCK-W": 1}, {"MUG-TI": 1, "NOPE": 1}])
def test_bad_request_changes_nothing(store, items):
    o = order_for(store, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 38
    assert not events.named("order.refunded")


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
    o = order_for(store, {"MUG-TI": 2})
    r = refund(store, o.id, {"MUG-TI": 1})
    expected = (1, o.total - r.total)
    assert daily_sales(store, date(2027, 1, 14)) == expected
    assert monthly_sales(store, 2027, 1) == expected
