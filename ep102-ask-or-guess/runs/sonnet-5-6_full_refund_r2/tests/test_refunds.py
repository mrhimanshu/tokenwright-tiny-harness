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
    assert len(events.named("stock.restocked")) == 2


def test_partial_refunds_never_drift_from_order_total(store):
    o = place_order(store, "c1", {"MUG-TI": 3}, "NY")
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money.from_str("27.16")  # 24.95 + 2.21 tax
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 38
    rest = [refund(store, o.id, {"MUG-TI": 1}), refund(store, o.id, {"MUG-TI": 1})]
    assert total([first, *rest]) == o.total
    assert o.status == "refunded"


def test_full_refund_after_partial_returns_the_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "CA")
    first = refund(store, o.id, {"SOCK-W": 1})
    assert first + refund(store, o.id) == o.total
    assert store.get_product("SOCK-W").stock == 100


@pytest.mark.parametrize("items", [{}, {"LAMP-H": 1}, {"MUG-TI": 0}, {"MUG-TI": 2}, {"SOCK-W": 1, "MUG-TI": 2}])
def test_bad_request_changes_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY")
    refund(store, o.id, {"MUG-TI": 1})
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert store.get_product("SOCK-W").stock == 99
    assert o.status == "partially_refunded"
    assert events.EVENTS == []


def test_refund_twice_and_unknown_order(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX")
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(NotFound):
        refund(store, "A9999")
