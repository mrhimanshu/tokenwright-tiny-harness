import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund


@pytest.fixture
def order(store):
    return place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX")


def test_full_refund(store, order):
    r = refund(store, order.id)
    assert r.subtotal == Money.from_str("63.39")
    assert r.tax == Money.from_str("3.96")
    assert r.total == Money.from_str("67.35")
    assert order.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["total"] == "67.35"
    assert len(events.named("stock.restocked")) == 2


def test_partial_then_rest(store, order):
    r = refund(store, order.id, {"MUG-TI": 1})
    assert r.total == Money.from_str("26.51")
    assert order.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    rest = refund(store, order.id)
    assert rest.items == {"MUG-TI": 1, "SOCK-W": 1}
    assert order.status == "refunded"
    with pytest.raises(ValidationError):
        refund(store, order.id)


@pytest.mark.parametrize("items", [
    {}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5}, {"MUG-TI": 3},
    {"TENT-2P": 1}, {"MUG-TI": 1, "SOCK-W": 2},
])
def test_bad_request_changes_nothing(store, order, items):
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, order.id, items)
    assert order.status == "placed"
    assert store.get_product("MUG-TI").stock == 38
    assert events.EVENTS == []


def test_unknown_and_cancelled_orders(store, order):
    with pytest.raises(NotFound):
        refund(store, "nope")
    order.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, order.id)
