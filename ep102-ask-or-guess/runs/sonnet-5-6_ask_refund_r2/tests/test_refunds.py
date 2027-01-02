from datetime import date, datetime, timezone

import pytest

from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money, total
from shopkit.refunds import refund
from shopkit.reports import daily_sales, monthly_sales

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


def test_partial_refunds_add_up_to_what_was_charged(store, monkeypatch):
    o = order_for(store, {"LAMP-H": 3, "SOCK-W": 2})
    monkeypatch.setitem(config.TAX_RATES, "NY", 0)  # later rate change is irrelevant
    parts = [refund(store, o.id, {"LAMP-H": 1}) for _ in range(3)]
    assert o.status == "partially_refunded"
    parts.append(refund(store, o.id))
    assert parts[-1].items == {"SOCK-W": 2}
    assert o.status == "refunded"
    assert total(p.tax for p in parts) == o.tax
    assert total(p.total for p in parts) == o.total


@pytest.mark.parametrize("items", [
    {}, {"TENT-2P": 1}, {"MUG-TI": 0}, {"MUG-TI": 1.5}, {"MUG-TI": 3}, {"SOCK-W": 1, "MUG-TI": 3},
])
def test_bad_request_changes_nothing(store, items):
    o = order_for(store, {"MUG-TI": 2, "SOCK-W": 1})
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed" and not o.meta
    assert store.get_product("SOCK-W").stock == 99
    assert events.EVENTS == []


def test_cannot_refund_twice_or_unknown_or_cancelled(store):
    o = order_for(store, {"MUG-TI": 1})
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(NotFound):
        refund(store, "A9999")
    other = order_for(store, {"MUG-TI": 1})
    other.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, other.id)


def test_reports_are_net_of_refunds(store):
    o = order_for(store, {"MUG-TI": 2}, "OR")
    refund(store, o.id, {"MUG-TI": 1})
    expected = (1, Money.from_str("24.95"))
    assert daily_sales(store, date(2027, 1, 14)) == expected
    assert monthly_sales(store, 2027, 1) == expected
