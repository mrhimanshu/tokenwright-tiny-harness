import pytest
from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import total
from shopkit.refunds import refund

CART = {"MUG-TI": 3, "SOCK-W": 2}


@pytest.fixture
def order(store):
    return place_order(store, "c1", CART, "NY")


def test_full_refund(store, order):
    assert refund(store, order.id) == order.total
    assert order.status == "refunded"
    assert store.get_product("MUG-TI").stock == 37  # no automatic restock
    [e] = events.named("order.refunded")
    assert e["amount"] == order.total.plain()
    assert e["items"] == CART


def test_partials_add_up_to_total(store, order, monkeypatch):
    monkeypatch.setitem(config.TAX_RATES, "NY", 0)  # later rate changes don't matter
    amounts = [refund(store, order.id, {"MUG-TI": 1})]
    assert order.status == "partially_refunded"
    amounts.append(refund(store, order.id, {"SOCK-W": 2}))
    amounts.append(refund(store, order.id))
    assert total(amounts) == order.total
    assert order.status == "refunded"


def test_cannot_refund_twice(store, order):
    refund(store, order.id)
    with pytest.raises(ValidationError):
        refund(store, order.id)


@pytest.mark.parametrize("items", [{}, {"NOPE": 1}, {"MUG-TI": 0}, {"MUG-TI": 4}, {"MUG-TI": 1, "SOCK-W": 3}])
def test_bad_items_change_nothing(store, order, items):
    with pytest.raises(ValidationError):
        refund(store, order.id, items)
    assert order.status == "placed"
    assert not order.meta
    assert not events.named("order.refunded")


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
