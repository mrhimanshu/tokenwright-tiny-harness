from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def order_of(store, cart, region="NY"):
    return place_order(store, "c1", cart, region, now=NOON)


def test_full_refund(store):
    o = order_of(store, {"MUG-TI": 2, "SOCK-W": 1})
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["order_id"] == o.id


def test_partial_then_rest(store):
    o = order_of(store, {"MUG-TI": 2, "SOCK-W": 1})
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money(2495 + 221)  # 2495 * 0.08875 = 221.43
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    assert first + refund(store, o.id) == o.total
    assert o.status == "refunded"


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_unit_by_unit_adds_up_to_total(store, region):
    o = order_of(store, {"LAMP-H": 8}, region)
    amounts = [refund(store, o.id, {"LAMP-H": 1}) for _ in range(8)]
    assert sum(a.cents for a in amounts) == o.total.cents
    assert all(a.cents >= 0 for a in amounts)
    assert o.status == "refunded"


@pytest.mark.parametrize("items", [
    {}, {"TENT-2P": 1}, {"MUG-TI": 3}, {"MUG-TI": 0}, {"MUG-TI": -1},
    {"MUG-TI": 1.5}, {"MUG-TI": 1, "TENT-2P": 1},
])
def test_bad_request_changes_nothing(store, items):
    o = order_of(store, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 38
    assert not events.named("order.refunded")


def test_earlier_refunds_count(store):
    o = order_of(store, {"MUG-TI": 2})
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
