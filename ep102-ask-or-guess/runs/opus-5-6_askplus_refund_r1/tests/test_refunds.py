import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund


@pytest.fixture
def order(store):
    return place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY")


def test_full_refund(store, order):
    # goods 63.39, tax 5.6258... -> 5.63
    assert refund(store, order.id) == Money.from_str("69.02")
    assert order.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded") == [{
        "name": "order.refunded", "order_id": order.id, "customer_id": "c1",
        "amount": "69.02", "items": {"MUG-TI": 2, "SOCK-W": 1},
    }]
    assert len(events.named("stock.restocked")) == 2


def test_partial_then_rest(store, order):
    assert refund(store, order.id, {"MUG-TI": 1}) == Money.from_str("27.16")
    assert order.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    with pytest.raises(ValidationError):
        refund(store, order.id, {"MUG-TI": 2})
    # goods 38.44, tax 3.41155 -> 3.41
    assert refund(store, order.id) == Money.from_str("41.85")
    assert order.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    with pytest.raises(ValidationError):
        refund(store, order.id)


def test_tax_rounds_half_up(store):
    store.get_product("SOCK-W").price = Money(200)
    o = place_order(store, "c1", {"SOCK-W": 1}, "TX")
    assert refund(store, o.id) == Money(213)  # tax is 12.5 cents


def test_uses_price_paid(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR")
    store.get_product("MUG-TI").price = Money(9999)
    assert refund(store, o.id) == Money.from_str("24.95")


@pytest.mark.parametrize("items", [
    {}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5},
    {"LAMP-H": 1}, {"SOCK-W": 1, "MUG-TI": 3},
])
def test_bad_items_change_nothing(store, order, items):
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, order.id, items)
    assert order.status == "placed"
    assert store.get_product("SOCK-W").stock == 99
    assert store.get_product("MUG-TI").stock == 38
    assert events.EVENTS == []


def test_cancelled_and_unknown_orders(store, order):
    order.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, order.id)
    with pytest.raises(NotFound):
        refund(store, "A9999")
