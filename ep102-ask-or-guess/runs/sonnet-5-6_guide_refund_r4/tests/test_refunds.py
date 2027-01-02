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
    (event,) = events.named("order.refunded")
    assert event["amount"] == o.total.plain()
    assert event["items"] == {"MUG-TI": 2, "SOCK-W": 1}


def test_partial_refunds_add_up_to_amount_paid(store):
    o = place_order(store, "c1", {"LAMP-H": 3, "SOCK-W": 2}, "NY")
    amounts = [refund(store, o.id, {"LAMP-H": 1}) for _ in range(3)]
    assert o.status == "partially_refunded"
    amounts.append(refund(store, o.id))
    assert total(amounts) == o.total
    assert all(a > Money.zero() for a in amounts)
    assert o.status == "refunded"
    assert store.get_product("LAMP-H").stock == 8


@pytest.mark.parametrize("items", [{}, {"TENT-2P": 1}, {"MUG-TI": 0}, {"MUG-TI": 3}, {"MUG-TI": 1.0},
                                   {"MUG-TI": 1, "SOCK-W": 9}])
def test_bad_request_changes_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY")
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed" and not o.meta and not events.EVENTS
    assert store.get_product("MUG-TI").stock == 38


def test_cannot_refund_twice_or_unknown_order(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX")
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(NotFound):
        refund(store, "nope")
