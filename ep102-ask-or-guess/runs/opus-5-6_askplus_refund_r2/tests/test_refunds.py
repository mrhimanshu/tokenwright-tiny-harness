import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund


def test_full_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY")
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded") == [{
        "name": "order.refunded", "order_id": o.id, "amount": o.total.plain(),
        "items": {"MUG-TI": 2, "SOCK-W": 1}, "status": "refunded",
    }]
    assert len(events.named("stock.restocked")) == 2


def test_partial_refund_includes_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX")
    # 24.95 + 6.25% (1.559375 -> 1.56)
    assert refund(store, o.id, {"MUG-TI": 1}) == Money.from_str("26.51")
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39


def test_partial_tax_rounds_half_up(store):
    store.get_product("LAMP-H").price = Money(200)
    o = place_order(store, "c1", {"LAMP-H": 2}, "TX")
    assert refund(store, o.id, {"LAMP-H": 1}) == Money(213)  # tax is 12.5 cents


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_partials_add_up_to_order_total(store, region):
    o = place_order(store, "c1", {"LAMP-H": 7, "SOCK-W": 2}, region)
    paid = Money.zero()
    for _ in range(7):
        paid += refund(store, o.id, {"LAMP-H": 1})
    assert o.status == "partially_refunded"
    paid += refund(store, o.id)
    assert paid == o.total
    assert o.status == "refunded"
    assert store.get_product("LAMP-H").stock == 8
    assert store.get_product("SOCK-W").stock == 100


def test_refund_uses_price_paid(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR")
    store.get_product("MUG-TI").price = Money.from_str("99.00")
    assert refund(store, o.id, {"MUG-TI": 1}) == Money.from_str("24.95")


@pytest.mark.parametrize("items", [
    {}, ["MUG-TI"], {"NOPE": 1}, {"SOCK-W": 1}, {"MUG-TI": 0}, {"MUG-TI": -1},
    {"MUG-TI": 1.0}, {"MUG-TI": True}, {"MUG-TI": 3}, {"MUG-TI": 1, "NOPE": 1},
])
def test_bad_items_change_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert (o.status, o.meta, events.EVENTS) == ("placed", {}, [])
    assert store.get_product("MUG-TI").stock == 38


def test_over_refund_across_calls(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    refund(store, o.id)
    for items in (None, {"MUG-TI": 1}):
        with pytest.raises(ValidationError):
            refund(store, o.id, items)
    assert store.get_product("MUG-TI").stock == 40


def test_cancelled_and_unknown_orders(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY")
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(NotFound):
        refund(store, "A9999")
