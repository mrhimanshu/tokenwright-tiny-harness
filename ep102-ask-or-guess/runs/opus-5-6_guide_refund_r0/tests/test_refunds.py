from decimal import Decimal

import pytest
from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money, total
from shopkit.refunds import refund


def test_full_refund(store):
    o = place_order(store, "c1", {"TENT-2P": 1, "MUG-TI": 2}, "NY")
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("TENT-2P").stock == 12
    assert store.get_product("MUG-TI").stock == 40
    assert len(events.named("stock.restocked")) == 2
    assert events.named("order.refunded") == [{
        "name": "order.refunded", "order_id": o.id, "customer_id": "c1",
        "amount": o.total.plain(), "items": {"TENT-2P": 1, "MUG-TI": 2}, "status": "refunded",
    }]


def test_partial_refund_then_rest(store):
    o = place_order(store, "c1", {"TENT-2P": 1, "MUG-TI": 2}, "TX")
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money.from_str("26.51")  # 24.95 + 6.25%
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    assert store.get_product("TENT-2P").stock == 11
    assert refund(store, o.id) == o.total - first
    assert o.status == "refunded"
    assert events.named("order.refunded")[1]["items"] == {"TENT-2P": 1, "MUG-TI": 1}


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_unit_by_unit_refunds_add_up_to_total(store, region):
    o = place_order(store, "c1", {"LAMP-H": 7, "SOCK-W": 3}, region)
    parts = [refund(store, o.id, {sku: 1}) for sku in ["LAMP-H"] * 7 + ["SOCK-W"] * 3]
    assert total(parts) == o.total
    assert o.status == "refunded"


def test_later_price_and_tax_changes_do_not_matter(store, monkeypatch):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX")
    monkeypatch.setitem(config.TAX_RATES, "TX", Decimal("0.5"))
    store.get_product("MUG-TI").price = Money(1)
    assert refund(store, o.id) == o.total


@pytest.mark.parametrize("items", [
    {}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.0}, {"MUG-TI": True},
    {"MUG-TI": 3}, {"MUG-TI": 1, "SOCK-W": 1},
])
def test_bad_items_change_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed"
    assert o.meta == {}
    assert store.get_product("MUG-TI").stock == 38
    assert events.EVENTS == []


def test_cannot_refund_more_than_was_bought(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    assert store.get_product("MUG-TI").stock == 40


def test_unknown_and_cancelled_orders(store):
    with pytest.raises(NotFound):
        refund(store, "nope")
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY")
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
