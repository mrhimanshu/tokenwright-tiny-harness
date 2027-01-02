from datetime import date, datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund
from shopkit.reports import daily_sales, monthly_sales

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)
LATER = datetime(2027, 2, 2, 17, 0, tzinfo=timezone.utc)


def order(store):
    return place_order(store, "c1", {"MUG-TI": 3, "SOCK-W": 1}, "NY", now=NOON)


def test_full_refund(store):
    o = order(store)
    r = refund(store, o.id)
    assert r.total == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["total"] == o.total.plain()
    assert len(events.named("stock.restocked")) == 2
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_partial_then_rest_adds_up_to_charge(store):
    o = order(store)
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first.subtotal == Money(2495)
    assert first.tax == Money(221)  # 2495 * 0.08875 = 221.43
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 38
    rest = refund(store, o.id)
    assert rest.items == {"MUG-TI": 2, "SOCK-W": 1}
    assert first.total + rest.total == o.total


@pytest.mark.parametrize("items", [{}, {"TENT-2P": 1}, {"MUG-TI": 0}, {"MUG-TI": 4}, {"SOCK-W": 1, "MUG-TI": 4}])
def test_bad_request_changes_nothing(store, items):
    o = order(store)
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed"
    assert store.get_product("SOCK-W").stock == 99
    assert not events.named("order.refunded")


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")


def test_reports_subtract_on_refund_date(store):
    o = order(store)
    r = refund(store, o.id, {"MUG-TI": 1}, now=LATER)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert daily_sales(store, date(2027, 2, 2)) == (0, -r.total)
    assert monthly_sales(store, 2027, 2) == (0, -r.total)
