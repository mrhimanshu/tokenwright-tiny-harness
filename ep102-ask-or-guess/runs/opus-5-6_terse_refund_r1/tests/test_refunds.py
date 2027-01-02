from decimal import Decimal

import pytest
from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund


def test_full_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY")
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 38  # refunds don't restock
    assert events.named("order.refunded") == [{
        "name": "order.refunded", "order_id": o.id, "customer_id": "c1",
        "items": {"MUG-TI": 2, "SOCK-W": 1}, "amount": o.total.plain(),
    }]


def test_partial_refund_then_the_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX")
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money.from_str("26.51")  # 24.95 + 6.25%
    assert o.status == "placed"
    assert first + refund(store, o.id) == o.total
    assert o.status == "refunded"


def test_single_unit_refunds_add_up_to_the_total(store):
    o = place_order(store, "c1", {"LAMP-H": 7, "SOCK-W": 3}, "NY")
    paid_back = Money.zero()
    for sku, n in (("LAMP-H", 7), ("SOCK-W", 3)):
        for _ in range(n):
            paid_back += refund(store, o.id, {sku: 1})
    assert paid_back == o.total


def test_uses_prices_and_tax_charged_at_checkout(store, monkeypatch):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY")
    store.get_product("MUG-TI").price = Money(1)
    monkeypatch.setitem(config.TAX_RATES, "NY", Decimal("0.5"))
    assert refund(store, o.id) == o.total


def test_cannot_refund_twice(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    assert len(events.named("order.refunded")) == 2


@pytest.mark.parametrize("items", [
    {}, {"SOCK-W": 1}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5}, {"MUG-TI": True},
    {"MUG-TI": 3}, {"MUG-TI": 1, "SOCK-W": 1},
])
def test_bad_items_change_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.meta == {} and o.status == "placed"
    assert events.named("order.refunded") == []


def test_unknown_and_cancelled_orders(store):
    with pytest.raises(NotFound):
        refund(store, "nope")
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY")
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
