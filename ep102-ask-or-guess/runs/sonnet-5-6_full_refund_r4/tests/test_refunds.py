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
    assert events.named("order.refunded")[0]["order_id"] == o.id
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_partial_then_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 3}, "NY")
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money(2495 + 221)
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 38
    assert first + refund(store, o.id) == o.total
    assert o.status == "refunded"


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_unit_by_unit_adds_up_to_total(store, region):
    o = place_order(store, "c1", {"LAMP-H": 8}, region)
    amounts = [refund(store, o.id, {"LAMP-H": 1}) for _ in range(8)]
    assert total(amounts) == o.total
    assert all(a >= Money(0) for a in amounts)
    assert o.status == "refunded"


@pytest.mark.parametrize("items", [
    {}, {"TENT-2P": 1}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5}, {"MUG-TI": 3},
    {"MUG-TI": 1, "TENT-2P": 1},
])
def test_bad_items_change_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 38
    assert not events.named("order.refunded")


def test_cannot_exceed_bought_across_refunds(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
