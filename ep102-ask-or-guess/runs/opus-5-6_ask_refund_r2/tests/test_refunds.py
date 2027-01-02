import pytest
from shopkit import events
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
    assert len(events.named("stock.restocked")) == 2
    assert events.named("order.refunded") == [{
        "name": "order.refunded", "order_id": o.id, "customer_id": "c1",
        "items": {"MUG-TI": 2, "SOCK-W": 1}, "amount": o.total.plain(),
    }]
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_partial_refund_taxed_at_regional_rate(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX")
    assert refund(store, o.id, {"MUG-TI": 1}) == Money(2495 + 156)
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 39
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    refund(store, o.id)
    assert o.status == "refunded"


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_partial_refunds_add_up_to_order_total(store, region):
    o = place_order(store, "c1", {"LAMP-H": 7, "SOCK-W": 3}, region)
    parts = [refund(store, o.id, {"LAMP-H": 1}) for _ in range(7)]
    parts += [refund(store, o.id, {"SOCK-W": 1}) for _ in range(3)]
    assert total(parts) == o.total
    assert o.status == "refunded"


@pytest.mark.parametrize("items", [
    {}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5}, {"MUG-TI": True},
    {"MUG-TI": 3}, {"MUG-TI": 1, "TENT-2P": 1},
])
def test_bad_items_change_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert store.get_product("MUG-TI").stock == 38
    assert o.meta == {} and o.status == "placed"
    assert events.EVENTS == []


def test_unknown_and_cancelled_orders(store):
    with pytest.raises(NotFound):
        refund(store, "nope")
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY")
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
