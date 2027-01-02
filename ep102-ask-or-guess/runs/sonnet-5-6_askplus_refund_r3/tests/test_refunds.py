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
    event = events.named("order.refunded")[0]
    assert event["amount"] == o.total.plain()
    assert len(events.named("stock.restocked")) == 2


def test_partial_refunds_add_up_to_total(store):
    o = place_order(store, "c1", {"LAMP-H": 3}, "NY")
    first = refund(store, o.id, {"LAMP-H": 1})
    assert first == Money(399 + 35)  # 399 * 0.08875 = 35.41
    assert o.status == "partially_refunded"
    rest = [refund(store, o.id, {"LAMP-H": 1}), refund(store, o.id)]
    assert total([first, *rest]) == o.total
    assert o.status == "refunded"


def test_no_restock(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX")
    refund(store, o.id, restock=False)
    assert store.get_product("MUG-TI").stock == 39
    assert not events.named("stock.restocked")


@pytest.mark.parametrize("items", [{}, {"MUG-TI": 0}, {"MUG-TI": 3}, {"MUG-TI": 1.0}, {"SOCK-W": 1},
                                   {"MUG-TI": 1, "SOCK-W": 1}])
def test_bad_items_change_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX")
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 38
    assert not events.named("order.refunded")


def test_refused_orders(store):
    with pytest.raises(NotFound):
        refund(store, "nope")
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX")
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
