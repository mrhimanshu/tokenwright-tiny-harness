from datetime import date, datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money, total
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def _order(store, cart=None):
    return place_order(store, "c1", cart or {"MUG-TI": 3, "SOCK-W": 2}, "NY", now=NOON)


def test_full_refund(store):
    o = _order(store)
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    [e] = events.named("order.refunded")
    assert e["amount"] == o.total.plain()
    assert e["items"] == {"MUG-TI": 3, "SOCK-W": 2}
    assert len(events.named("stock.restocked")) == 2


def test_partial_refunds_add_up_to_what_was_paid(store):
    o = _order(store)
    amounts = [refund(store, o.id, {"MUG-TI": 1})]
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 38
    amounts.append(refund(store, o.id, {"SOCK-W": 1}))
    amounts.append(refund(store, o.id))
    assert total(amounts) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40


def test_partial_amount_includes_tax(store):
    o = _order(store, {"MUG-TI": 2})
    # 54.33 was charged for two; the odd cent goes on the first refund
    assert o.total == Money(5433)
    assert refund(store, o.id, {"MUG-TI": 1}) == Money(2717)
    assert refund(store, o.id, {"MUG-TI": 1}) == Money(2716)


@pytest.mark.parametrize("items", [
    {}, {"NOPE": 1}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5},
    {"MUG-TI": 4}, {"MUG-TI": 1, "SOCK-W": 3},
])
def test_bad_request_changes_nothing(store, items):
    o = _order(store)
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed"
    assert o.meta == {}
    assert store.get_product("MUG-TI").stock == 37
    assert events.EVENTS == []


def test_cannot_refund_twice(store):
    o = _order(store)
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
