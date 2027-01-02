import pytest
from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money, total
from shopkit.refunds import refund


def test_full_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY")
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded") == [{
        "name": "order.refunded", "order_id": o.id, "customer_id": "c1",
        "items": {"MUG-TI": 2, "SOCK-W": 1}, "amount": o.total.plain(),
    }]
    assert len(events.named("stock.restocked")) == 2


def test_partial_refund_includes_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX")
    assert refund(store, o.id, {"MUG-TI": 1}) == Money.from_str("26.51")  # 24.95 + 1.56
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_partial_refunds_add_up_to_total(store, region):
    o = place_order(store, "c1", {"LAMP-H": 7, "SOCK-W": 3}, region)
    amounts = [refund(store, o.id, {"LAMP-H": 1}) for _ in range(5)]
    amounts.append(refund(store, o.id, {"SOCK-W": 2}))
    amounts.append(refund(store, o.id))
    assert total(amounts) == o.total
    assert o.status == "refunded"


def test_uses_tax_charged_not_current_rate(store, monkeypatch):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX")
    monkeypatch.setitem(config.TAX_RATES, "TX", 0)
    assert refund(store, o.id) == o.total


def test_cannot_refund_twice(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    refund(store, o.id)
    for items in (None, {"MUG-TI": 1}):
        with pytest.raises(ValidationError):
            refund(store, o.id, items)
    assert store.get_product("MUG-TI").stock == 40


@pytest.mark.parametrize("items", [
    {}, ["MUG-TI"], {"SOCK-W": 1}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5},
    {"MUG-TI": True}, {"MUG-TI": 3}, {"MUG-TI": 1, "NOPE": 1},
])
def test_bad_items_change_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed" and not o.meta
    assert store.get_product("MUG-TI").stock == 38
    assert events.EVENTS == []


def test_unknown_and_cancelled_orders(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY")
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
