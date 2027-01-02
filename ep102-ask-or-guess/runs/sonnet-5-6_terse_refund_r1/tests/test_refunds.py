import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import total
from shopkit.refunds import refund


def test_full_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    r = refund(store, o.id)
    assert (r.subtotal, r.tax, r.total) == (o.subtotal, o.tax, o.total)
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 38
    assert events.named("order.refunded")[0]["total"] == o.total.plain()


def test_partial_refunds_add_up_to_charge(store):
    o = place_order(store, "c1", {"MUG-TI": 3, "SOCK-W": 2, "LAMP-H": 1}, "NY")
    first = refund(store, o.id, {"MUG-TI": 1})
    assert o.status == "partially_refunded"
    rest = [refund(store, o.id, {"SOCK-W": 1}), refund(store, o.id)]
    assert total(r.total for r in [first, *rest]) == o.total
    assert o.status == "refunded"


@pytest.mark.parametrize("items", [{}, {"NOPE": 1}, {"MUG-TI": 0}, {"MUG-TI": 1.5}, {"MUG-TI": 3}])
def test_bad_items(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed"
    assert not events.named("order.refunded")


def test_cannot_refund_twice(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY")
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_cancelled_and_unknown_orders(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY")
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(NotFound):
        refund(store, "A9999")
