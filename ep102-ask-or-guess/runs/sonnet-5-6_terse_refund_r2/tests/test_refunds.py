import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money, total
from shopkit.refunds import refund


def order(store):
    return place_order(store, "c1", {"MUG-TI": 3, "SOCK-W": 1}, "NY")


def test_full_refund(store):
    o = order(store)
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 37
    [e] = events.named("order.refunded")
    assert e["amount"] == o.total.plain() and e["full"]
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_partials_add_up_to_total(store):
    o = order(store)
    amounts = [refund(store, o.id, {"MUG-TI": 1})]
    assert o.status == "partially_refunded"
    amounts.append(refund(store, o.id, {"MUG-TI": 1, "SOCK-W": 1}))
    amounts.append(refund(store, o.id))
    assert total(amounts) == o.total
    assert o.status == "refunded"


def test_uses_price_paid(store):
    o = order(store)
    store.get_product("MUG-TI").price = Money(1)
    assert refund(store, o.id, {"MUG-TI": 3, "SOCK-W": 1}) == o.total


@pytest.mark.parametrize("items", [{}, {"NOPE": 1}, {"MUG-TI": 0}, {"MUG-TI": 1.5}, {"MUG-TI": 4},
                                   {"SOCK-W": 1, "MUG-TI": 4}])
def test_bad_items_change_nothing(store, items):
    o = order(store)
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed" and not o.meta and not events.named("order.refunded")


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
