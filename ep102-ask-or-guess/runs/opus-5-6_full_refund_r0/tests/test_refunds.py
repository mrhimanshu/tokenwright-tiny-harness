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
    assert [e["order_id"] for e in events.named("order.refunded")] == [o.id]
    assert len(events.named("stock.restocked")) == 2
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_partial_then_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX")
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money(2495 + 156)  # tax 155.94
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    assert first + refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40


def test_partial_tax_rounds_half_up(store):
    store.get_product("LAMP-H").price = Money(200)
    o = place_order(store, "c1", {"LAMP-H": 2}, "TX")
    assert refund(store, o.id, {"LAMP-H": 1}) == Money(213)  # tax 12.5


def test_piecemeal_refunds_never_exceed_total(store):
    store.get_product("LAMP-H").price = Money(200)
    o = place_order(store, "c1", {"LAMP-H": 2}, "TX")
    assert o.total == Money(425)
    assert refund(store, o.id, {"LAMP-H": 1}) == Money(213)
    assert refund(store, o.id, {"LAMP-H": 1}) == Money(212)
    assert o.status == "refunded"


@pytest.mark.parametrize("items", [
    {}, {"NOPE": 1}, {"SOCK-W": 1}, {"MUG-TI": 2}, {"MUG-TI": 0}, {"MUG-TI": -1},
    {"MUG-TI": 1.0}, {"LAMP-H": 1, "MUG-TI": 2},
])
def test_bad_items_change_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2, "LAMP-H": 1}, "NY")
    refund(store, o.id, {"MUG-TI": 1})
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    assert store.get_product("LAMP-H").stock == 7
    assert events.EVENTS == []


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
