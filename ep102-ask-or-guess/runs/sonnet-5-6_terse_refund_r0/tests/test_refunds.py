import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money, total
from shopkit.refunds import refund


def order_for(store):
    return place_order(store, "c1", {"MUG-TI": 3, "SOCK-W": 1}, "NY")


def test_full_refund(store):
    o = order_for(store)
    r = refund(store, o.id)
    assert (r.subtotal, r.tax, r.total) == (o.subtotal, o.tax, o.total)
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 37
    assert events.named("order.refunded")[0]["total"] == o.total.plain()


def test_partial_refunds_add_up_to_charge(store):
    o = order_for(store)
    parts = [refund(store, o.id, {"MUG-TI": 1})]
    assert o.status == "partially_refunded"
    parts.append(refund(store, o.id, {"MUG-TI": 1}))
    parts.append(refund(store, o.id))
    assert parts[-1].items == {"MUG-TI": 1, "SOCK-W": 1}
    assert total(p.tax for p in parts) == o.tax
    assert total(p.total for p in parts) == o.total
    assert o.status == "refunded"


@pytest.mark.parametrize("items", [{}, {"NOPE": 1}, {"MUG-TI": 0}, {"MUG-TI": 4}, {"MUG-TI": 1.5}])
def test_bad_items_change_nothing(store, items):
    o = order_for(store)
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed" and not o.meta
    assert not events.named("order.refunded")


def test_cannot_refund_twice_or_unknown(store):
    o = order_for(store)
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(NotFound):
        refund(store, "nope")
