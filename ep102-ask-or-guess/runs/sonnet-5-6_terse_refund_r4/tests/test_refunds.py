import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import total
from shopkit.refunds import refund


@pytest.fixture
def order(store):
    return place_order(store, "c1", {"MUG-TI": 3, "SOCK-W": 1}, "NY")


def test_full_refund(store, order):
    assert refund(store, order.id) == order.total
    assert order.status == "refunded"
    assert store.get_product("MUG-TI").stock == 37
    event, = events.named("order.refunded")
    assert event["amount"] == order.total.plain()
    assert event["items"] == {"MUG-TI": 3, "SOCK-W": 1}
    assert event["full"] is True


def test_partial_refunds_add_up_to_total(store, order):
    amounts = [refund(store, order.id, {"MUG-TI": 1})]
    assert order.status == "partially_refunded"
    amounts.append(refund(store, order.id, {"MUG-TI": 1}))
    amounts.append(refund(store, order.id))
    assert total(amounts) == order.total
    assert order.status == "refunded"


@pytest.mark.parametrize("items", [
    {}, {"NOPE": 1}, {"MUG-TI": 0}, {"MUG-TI": 1.5}, {"MUG-TI": 4}, {"SOCK-W": 1, "MUG-TI": 4},
])
def test_bad_items_change_nothing(store, order, items):
    with pytest.raises(ValidationError):
        refund(store, order.id, items)
    assert order.status == "placed"
    assert order.meta == {}
    assert not events.named("order.refunded")


def test_cannot_refund_twice(store, order):
    refund(store, order.id)
    with pytest.raises(ValidationError):
        refund(store, order.id)
    with pytest.raises(ValidationError):
        refund(store, order.id, {"SOCK-W": 1})


def test_cancelled_and_unknown_orders(store, order):
    order.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, order.id)
    with pytest.raises(NotFound):
        refund(store, "A9999")
