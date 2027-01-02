from datetime import datetime, timezone, date

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund
from shopkit.reports import daily_sales, monthly_sales

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def order(store, cart, region="NY"):
    return place_order(store, "c1", cart, region, now=NOON)


def test_full_refund(store):
    o = order(store, {"MUG-TI": 2, "SOCK-W": 1})
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["order_id"] == o.id
    assert len(events.named("stock.restocked")) == 2


def test_partial_then_rest(store):
    o = order(store, {"MUG-TI": 3})
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money(2495 + 221)  # 24.95 * 8.875% = 2.214
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 38
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total - first)
    assert first + refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert monthly_sales(store, 2027, 1) == (1, Money.zero())


@pytest.mark.parametrize("sku", ["MUG-TI", "SOCK-W", "LAMP-H", "TENT-2P"])
@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_unit_by_unit_adds_up_to_charge(store, sku, region):
    o = order(store, {sku: 8}, region)
    amounts = [refund(store, o.id, {sku: 1}) for _ in range(8)]
    assert all(a >= Money.zero() for a in amounts)
    assert sum(a.cents for a in amounts) == o.total.cents


@pytest.mark.parametrize("items", [{}, {"SOCK-W": 1}, {"MUG-TI": 0}, {"MUG-TI": -1},
                                   {"MUG-TI": 1.0}, {"MUG-TI": True}, {"MUG-TI": 3},
                                   {"MUG-TI": 1, "SOCK-W": 1}])
def test_bad_items_change_nothing(store, items):
    o = order(store, {"MUG-TI": 2})
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert (o.status, o.meta, store.get_product("MUG-TI").stock) == ("placed", {}, 38)
    assert events.EVENTS == []


def test_refused_orders(store):
    with pytest.raises(NotFound):
        refund(store, "nope")
    o = order(store, {"MUG-TI": 1})
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    c = order(store, {"MUG-TI": 1})
    c.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, c.id)
