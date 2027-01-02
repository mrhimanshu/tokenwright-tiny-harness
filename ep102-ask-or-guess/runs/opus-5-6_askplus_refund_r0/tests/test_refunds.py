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
    assert events.named("order.refunded") == [
        {"name": "order.refunded", "order_id": order.id, "amount": "69.02"}
    ]
    assert len(events.named("stock.restocked")) == 2


def test_partial_refunds_accumulate(store, order):
    # goods 24.95, tax 2.2143... -> 2.21
    assert refund(store, order.id, {"MUG-TI": 1}) == Money.from_str("27.16")
    assert order.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    with pytest.raises(ValidationError):
        refund(store, order.id, {"MUG-TI": 2})
    # None refunds the rest: goods 38.44, tax 3.41155 -> 3.41
    assert refund(store, order.id) == Money.from_str("41.85")
    assert order.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    for items in (None, {"MUG-TI": 1}):
        with pytest.raises(ValidationError):
            refund(store, order.id, items)


def test_tax_rounds_half_up(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "CA")
    store.get_product("MUG-TI").price = Money(1)  # refunds use the price paid
    assert refund(store, o.id) == Money.from_str("26.76")
    store.get_product("MUG-TI").price = Money(1000)
    o = place_order(store, "c1", {"MUG-TI": 1}, "CA")
    assert refund(store, o.id) == Money(1073)  # tax is exactly 72.5 cents


@pytest.mark.parametrize("items", [
    {}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5}, {"MUG-TI": 3},
    {"TENT-2P": 1}, {"MUG-TI": 1, "SOCK-W": 2},
])
def test_bad_items_change_nothing(store, order, items):
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, order.id, items)
    assert order.status == "placed"
    assert order.meta == {}
    assert store.get_product("MUG-TI").stock == 38
    assert events.EVENTS == []


def test_unknown_and_cancelled_orders(store, order):
    with pytest.raises(NotFound):
        refund(store, "nope")
    order.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, order.id)
